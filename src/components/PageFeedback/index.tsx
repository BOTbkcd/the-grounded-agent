import {useCallback, useEffect, useRef, useState} from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import IconAsset from '@site/src/components/IconAsset';
import styles from './styles.module.css';

type Choice = 'helpful' | 'not_helpful';
type PendingAction =
  | {kind: 'vote'; choice: Choice}
  | {kind: 'comment'; choice: Choice; comment: string};
type FeedbackConfig = {apiUrl?: string; turnstileSiteKey?: string};
type TurnstileOptions = {
  sitekey: string;
  action: string;
  size: 'invisible';
  execution: 'execute';
  callback: (token: string) => void;
  'error-callback': () => void;
  'expired-callback': () => void;
};
type TurnstileApi = {
  render: (container: HTMLElement, options: TurnstileOptions) => string;
  execute: (widgetId: string) => void;
  reset: (widgetId: string) => void;
  remove: (widgetId: string) => void;
};
type VoteResponse = {helpful: number};

declare global {
  interface Window {
    turnstile?: TurnstileApi;
  }
}

let turnstileLoadPromise: Promise<TurnstileApi> | undefined;

function loadTurnstile(): Promise<TurnstileApi> {
  if (window.turnstile) {
    return Promise.resolve(window.turnstile);
  }
  if (!turnstileLoadPromise) {
    turnstileLoadPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src =
        'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.async = true;
      script.onload = () => {
        if (window.turnstile) {
          resolve(window.turnstile);
        } else {
          reject(new Error('Turnstile did not initialize.'));
        }
      };
      script.onerror = () => reject(new Error('Turnstile failed to load.'));
      document.head.append(script);
    }).catch((error: unknown) => {
      turnstileLoadPromise = undefined;
      throw error;
    });
  }
  return turnstileLoadPromise;
}

function readChoice(pageId: string): Choice | null {
  try {
    const value = localStorage.getItem('page-feedback:choice:' + pageId);
    return value === 'helpful' || value === 'not_helpful' ? value : null;
  } catch {
    return null;
  }
}

function getVisitorId(): string | null {
  try {
    const key = 'page-feedback:visitor';
    const existing = localStorage.getItem(key);
    if (existing) {
      return existing;
    }
    const visitorId = crypto.randomUUID();
    localStorage.setItem(key, visitorId);
    return visitorId;
  } catch {
    return null;
  }
}

function endpoint(apiUrl: string, path = '/votes'): string {
  return apiUrl.replace(/\/+$/, '') + path;
}

export default function PageFeedback({pageId}: {pageId: string}) {
  const {siteConfig} = useDocusaurusContext();
  const config = siteConfig.customFields?.pageFeedback as
    | FeedbackConfig
    | undefined;
  const apiUrl = config?.apiUrl ?? '';
  const turnstileSiteKey = config?.turnstileSiteKey ?? '';
  const enabled = Boolean(apiUrl && turnstileSiteKey);
  const widgetContainerRef = useRef<HTMLDivElement>(null);
  const widgetIdRef = useRef<string | null>(null);
  const pendingActionRef = useRef<PendingAction | null>(null);
  const submitActionRef = useRef<
    (action: PendingAction, token: string) => Promise<void>
  >(async () => {});
  const [helpful, setHelpful] = useState<number | null>(null);
  const [choice, setChoice] = useState<Choice | null>(null);
  const [suggestion, setSuggestion] = useState('');
  const [suggestionSaved, setSuggestionSaved] = useState(false);
  const [widgetReady, setWidgetReady] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState('');

  const submitAction = useCallback(
    async (action: PendingAction, token: string) => {
      try {
        const visitorId = getVisitorId();
        if (!visitorId) {
          throw new Error('storage');
        }
        const isComment = action.kind === 'comment';
        const response = await fetch(
          endpoint(apiUrl, isComment ? '/comments' : '/votes'),
          {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
              pageId,
              choice: action.choice,
              visitorId,
              turnstileToken: token,
              ...(action.kind === 'comment'
                ? {comment: action.comment}
                : {}),
            }),
          },
        );
        if (response.status === 429) {
          throw new Error('rate-limited');
        }
        if (response.status === 409) {
          throw new Error('vote-required');
        }
        if (!response.ok) {
          throw new Error('request-failed');
        }
        if (isComment) {
          const result = (await response.json()) as {saved: boolean};
          if (result.saved !== true) {
            throw new Error('invalid-response');
          }
          setSuggestionSaved(true);
          setMessage('Thanks for the suggestion.');
        } else {
          const result = (await response.json()) as VoteResponse;
          if (!Number.isInteger(result.helpful) || result.helpful < 0) {
            throw new Error('invalid-response');
          }
          setHelpful(result.helpful);
          setChoice(action.choice);
          setSuggestionSaved(false);
          try {
            localStorage.setItem(
              'page-feedback:choice:' + pageId,
              action.choice,
            );
          } catch {
            setMessage('Vote saved; this browser may not remember your choice.');
            return;
          }
          setMessage('Thanks for your feedback.');
        }
      } catch (error) {
        const errorMessage =
          error instanceof Error && error.message === 'rate-limited'
            ? 'Please wait a moment before trying again.'
            : error instanceof Error && error.message === 'vote-required'
              ? 'Please vote again before sending a suggestion.'
              : 'Feedback could not be saved. Please try again.';
        setMessage(errorMessage);
      } finally {
        setIsSubmitting(false);
        if (widgetIdRef.current) {
          window.turnstile?.reset(widgetIdRef.current);
        }
      }
    },
    [apiUrl, pageId],
  );
  submitActionRef.current = submitAction;

  useEffect(() => {
    if (!enabled) {
      return;
    }
    let cancelled = false;
    setHelpful(null);
    setChoice(readChoice(pageId));
    setSuggestion('');
    setSuggestionSaved(false);
    setMessage('');
    void fetch(endpoint(apiUrl) + '?pageId=' + encodeURIComponent(pageId))
      .then(async (response) => {
        if (!response.ok) {
          throw new Error('request-failed');
        }
        return (await response.json()) as VoteResponse;
      })
      .then((result) => {
        if (!cancelled && Number.isInteger(result.helpful)) {
          setHelpful(Math.max(0, result.helpful));
        }
      })
      .catch(() => {
        if (!cancelled) {
          setMessage('Feedback is temporarily unavailable.');
        }
      });
    return () => {
      cancelled = true;
    };
  }, [apiUrl, enabled, pageId]);

  useEffect(() => {
    if (!enabled) {
      return;
    }
    let cancelled = false;
    let widgetId: string | null = null;
    void loadTurnstile()
      .then((turnstile) => {
        if (cancelled || !widgetContainerRef.current) {
          return;
        }
        widgetId = turnstile.render(widgetContainerRef.current, {
          sitekey: turnstileSiteKey,
          action: 'page_feedback',
          size: 'invisible',
          execution: 'execute',
          callback: (token) => {
            const action = pendingActionRef.current;
            pendingActionRef.current = null;
            if (action) {
              void submitActionRef.current(action, token);
            }
          },
          'error-callback': () => {
            pendingActionRef.current = null;
            setIsSubmitting(false);
            setMessage('Verification failed. Please try again.');
          },
          'expired-callback': () => {
            pendingActionRef.current = null;
            setIsSubmitting(false);
            setMessage('Verification expired. Please try again.');
          },
        });
        widgetIdRef.current = widgetId;
        setWidgetReady(true);
      })
      .catch(() => {
        if (!cancelled) {
          setMessage('Feedback verification is temporarily unavailable.');
        }
      });
    return () => {
      cancelled = true;
      if (widgetId) {
        window.turnstile?.remove(widgetId);
      }
      widgetIdRef.current = null;
      setWidgetReady(false);
    };
  }, [enabled, turnstileSiteKey]);

  function vote(selectedChoice: Choice) {
    if (!widgetReady || isSubmitting || !widgetIdRef.current) {
      return;
    }
    pendingActionRef.current = {kind: 'vote', choice: selectedChoice};
    setIsSubmitting(true);
    setMessage('Checking your vote…');
    try {
      window.turnstile?.execute(widgetIdRef.current);
    } catch {
      pendingActionRef.current = null;
      setIsSubmitting(false);
      setMessage('Verification failed. Please try again.');
    }
  }

  function sendSuggestion() {
    const comment = suggestion.trim();
    if (
      !widgetReady ||
      isSubmitting ||
      !widgetIdRef.current ||
      !choice ||
      !comment
    ) {
      return;
    }
    pendingActionRef.current = {kind: 'comment', choice, comment};
    setSuggestionSaved(false);
    setIsSubmitting(true);
    setMessage('Checking your suggestion…');
    try {
      window.turnstile?.execute(widgetIdRef.current);
    } catch {
      pendingActionRef.current = null;
      setIsSubmitting(false);
      setMessage('Verification failed. Please try again.');
    }
  }

  if (!enabled) {
    return null;
  }

  return (
    <section className={styles.feedback} aria-label="Page feedback">
      <span className={styles.prompt}>Was this page helpful?</span>
      <div className={styles.actions}>
        <button
          className={styles.button}
          type="button"
          aria-pressed={choice === 'helpful'}
          disabled={!widgetReady || isSubmitting}
          onClick={() => vote('helpful')}>
          <IconAsset file="thumbs-up.svg" width={16} height={16} />
          Helpful <span>{helpful ?? '…'}</span>
        </button>
        <button
          className={styles.button}
          type="button"
          aria-pressed={choice === 'not_helpful'}
          disabled={!widgetReady || isSubmitting}
          onClick={() => vote('not_helpful')}>
          <IconAsset file="thumbs-down.svg" width={16} height={16} />
          Not helpful
        </button>
      </div>
      {choice && (
        <div className={styles.suggestion}>
          <label
            className={styles.suggestionLabel}
            htmlFor="page-feedback-suggestion">
            Any ideas to make this page more useful? (optional)
          </label>
          <textarea
            className={styles.suggestionInput}
            id="page-feedback-suggestion"
            maxLength={500}
            value={suggestion}
            disabled={isSubmitting}
            placeholder="Share a suggestion…"
            onChange={(event) => {
              setSuggestion(event.target.value);
              setSuggestionSaved(false);
            }}
          />
          <div className={styles.suggestionFooter}>
            <span>{suggestion.length}/500</span>
            <button
              className={styles.button}
              type="button"
              disabled={!widgetReady || isSubmitting || !suggestion.trim()}
              onClick={sendSuggestion}>
              {suggestionSaved ? 'Update suggestion' : 'Send suggestion'}
            </button>
          </div>
        </div>
      )}
      <span className={styles.status} role="status" aria-live="polite">
        {(message === 'Thanks for your feedback.' ||
          message === 'Thanks for the suggestion.') && (
          <IconAsset file="tick.svg" width={14} height={14} />
        )}
        {message}
      </span>
      <div className={styles.turnstile} ref={widgetContainerRef} />
    </section>
  );
}
