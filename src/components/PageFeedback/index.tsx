import {useCallback, useEffect, useRef, useState, type ReactNode} from 'react';
import useDocusaurusContext from '@docusaurus/useDocusaurusContext';
import clsx from 'clsx';
import rough from 'roughjs';
import IconAsset from '@site/src/components/IconAsset';
import styles from './styles.module.css';

type Choice = 'helpful' | 'not_helpful';
type PendingAction =
  | {kind: 'vote'; choice: Choice; previousChoice: Choice | null}
  | {kind: 'comment'; choice: Choice; comment: string};
type FeedbackConfig = {apiUrl?: string; turnstileSiteKey?: string};
type TurnstileOptions = {
  sitekey: string;
  action: string;
  appearance: 'interaction-only';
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

const SVG_NS = 'http://www.w3.org/2000/svg';
const outlineGenerator = rough.generator();

function FeedbackCard({
  children,
  visible,
}: {
  children: ReactNode;
  visible: boolean;
}) {
  const cardRef = useRef<HTMLDivElement>(null);
  const outlineRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    const card = cardRef.current;
    const outline = outlineRef.current;
    if (!card || !outline) {
      return;
    }

    const drawOutline = () => {
      const width = card.clientWidth;
      const height = card.clientHeight;
      if (width < 6 || height < 6) {
        return;
      }
      outline.setAttribute('viewBox', `0 0 ${width} ${height}`);
      const shape = outlineGenerator.rectangle(3, 3, width - 6, height - 6, {
        roughness: 1.2,
        strokeWidth: 1.2,
        seed: 17,
      });
      outline.replaceChildren(
        ...outlineGenerator.toPaths(shape).map(({d, strokeWidth}) => {
          const path = document.createElementNS(SVG_NS, 'path');
          path.setAttribute('d', d);
          path.setAttribute('fill', 'none');
          path.setAttribute('stroke', 'var(--fd-primary)');
          path.setAttribute('stroke-opacity', '0.62');
          path.setAttribute('stroke-width', `${strokeWidth}`);
          return path;
        }),
      );
    };

    drawOutline();
    const observer = new ResizeObserver(drawOutline);
    observer.observe(card);
    return () => observer.disconnect();
  }, []);

  return (
    <div
      ref={cardRef}
      className={clsx(styles.card, visible && styles.cardVisible)}
      aria-hidden={!visible}>
      <svg
        ref={outlineRef}
        className={styles.outline}
        aria-hidden="true"
        focusable="false"
      />
      {children}
    </div>
  );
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

function writeChoice(pageId: string, choice: Choice | null): boolean {
  try {
    const key = 'page-feedback:choice:' + pageId;
    if (choice) {
      localStorage.setItem(key, choice);
    } else {
      localStorage.removeItem(key);
    }
    return true;
  } catch {
    return false;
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
  const repositoryUrl = `https://github.com/${siteConfig.organizationName}/${siteConfig.projectName}`;
  const enabled = Boolean(apiUrl && turnstileSiteKey);
  const feedbackSentinelRef = useRef<HTMLDivElement>(null);
  const widgetContainerRef = useRef<HTMLDivElement>(null);
  const widgetIdRef = useRef<string | null>(null);
  const turnstileTokenRef = useRef<string | null>(null);
  const turnstileExecutingRef = useRef(false);
  const pendingActionRef = useRef<PendingAction | null>(null);
  const submitActionRef = useRef<
    (action: PendingAction, token: string) => Promise<void>
  >(async () => {});
  const [helpful, setHelpful] = useState<number | null>(null);
  const [choice, setChoice] = useState<Choice | null>(null);
  const [pendingChoice, setPendingChoice] = useState<Choice | null>(null);
  const [noteOpen, setNoteOpen] = useState(false);
  const [suggestion, setSuggestion] = useState('');
  const [suggestionSaved, setSuggestionSaved] = useState(false);
  const [widgetReady, setWidgetReady] = useState(false);
  const [turnstileTokenReady, setTurnstileTokenReady] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [message, setMessage] = useState('');
  const [nearPageEnd, setNearPageEnd] = useState(false);
  const [feedbackFocused, setFeedbackFocused] = useState(false);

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
            keepalive: action.kind === 'vote',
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
          setPendingChoice(null);
          setNoteOpen(action.choice === 'not_helpful');
          setSuggestionSaved(false);
          if (!writeChoice(pageId, action.choice)) {
            setMessage('Vote saved; this browser may not remember your choice.');
            return;
          }
          setMessage('');
        }
      } catch (error) {
        if (action.kind === 'vote') {
          writeChoice(pageId, action.previousChoice);
          setChoice(action.previousChoice);
          setPendingChoice(null);
          setNoteOpen(false);
        }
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
    setNearPageEnd(false);
    setFeedbackFocused(false);
    const sentinel = feedbackSentinelRef.current;
    if (!sentinel) {
      return;
    }
    if (!('IntersectionObserver' in window)) {
      setNearPageEnd(true);
      return;
    }
    const observer = new IntersectionObserver(
      ([entry]) => setNearPageEnd(entry.isIntersecting),
      {rootMargin: '0px 0px 12% 0px'},
    );
    observer.observe(sentinel);
    return () => observer.disconnect();
  }, [enabled, pageId]);

  useEffect(() => {
    if (!enabled) {
      return;
    }
    let cancelled = false;
    setHelpful(null);
    const savedChoice = readChoice(pageId);
    setChoice(savedChoice);
    setPendingChoice(null);
    setNoteOpen(false);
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
    turnstileTokenRef.current = null;
    turnstileExecutingRef.current = false;
    setTurnstileTokenReady(false);
    void loadTurnstile()
      .then((turnstile) => {
        if (cancelled || !widgetContainerRef.current) {
          return;
        }
        widgetId = turnstile.render(widgetContainerRef.current, {
          sitekey: turnstileSiteKey,
          action: 'page_feedback',
          appearance: 'interaction-only',
          execution: 'execute',
          callback: (token) => {
            turnstileExecutingRef.current = false;
            const action = pendingActionRef.current;
            pendingActionRef.current = null;
            if (action) {
              turnstileTokenRef.current = null;
              setTurnstileTokenReady(false);
              void submitActionRef.current(action, token);
            } else {
              turnstileTokenRef.current = token;
              setTurnstileTokenReady(true);
            }
          },
          'error-callback': () => {
            turnstileExecutingRef.current = false;
            turnstileTokenRef.current = null;
            setTurnstileTokenReady(false);
            const action = pendingActionRef.current;
            pendingActionRef.current = null;
            if (action?.kind === 'vote') {
              writeChoice(pageId, action.previousChoice);
              setChoice(action.previousChoice);
              setPendingChoice(null);
              setNoteOpen(false);
            }
            setIsSubmitting(false);
            if (action) {
              setMessage('Verification failed. Please try again.');
            }
          },
          'expired-callback': () => {
            turnstileExecutingRef.current = false;
            turnstileTokenRef.current = null;
            setTurnstileTokenReady(false);
            const action = pendingActionRef.current;
            pendingActionRef.current = null;
            if (action?.kind === 'vote') {
              writeChoice(pageId, action.previousChoice);
              setChoice(action.previousChoice);
              setPendingChoice(null);
              setNoteOpen(false);
            }
            setIsSubmitting(false);
            if (action) {
              setMessage('Verification expired. Please try again.');
            }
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
      turnstileTokenRef.current = null;
      turnstileExecutingRef.current = false;
      if (widgetId) {
        window.turnstile?.remove(widgetId);
      }
      widgetIdRef.current = null;
      setWidgetReady(false);
    };
  }, [enabled, pageId, turnstileSiteKey]);

  useEffect(() => {
    const widgetId = widgetIdRef.current;
    if (
      !enabled ||
      !nearPageEnd ||
      !widgetReady ||
      turnstileTokenReady ||
      isSubmitting ||
      turnstileExecutingRef.current ||
      !widgetId
    ) {
      return;
    }
    turnstileExecutingRef.current = true;
    try {
      window.turnstile?.reset(widgetId);
      window.turnstile?.execute(widgetId);
    } catch {
      turnstileExecutingRef.current = false;
    }
  }, [enabled, isSubmitting, nearPageEnd, turnstileTokenReady, widgetReady]);

  function startAction(action: PendingAction) {
    const widgetId = widgetIdRef.current;
    if (!widgetReady || !widgetId || isSubmitting) {
      return;
    }
    setIsSubmitting(true);
    setMessage('');

    const token = turnstileTokenRef.current;
    if (token) {
      turnstileTokenRef.current = null;
      setTurnstileTokenReady(false);
      void submitActionRef.current(action, token);
      return;
    }

    pendingActionRef.current = action;
    if (turnstileExecutingRef.current) {
      return;
    }
    turnstileExecutingRef.current = true;
    try {
      window.turnstile?.reset(widgetId);
      window.turnstile?.execute(widgetId);
    } catch {
      turnstileExecutingRef.current = false;
      pendingActionRef.current = null;
      if (action.kind === 'vote') {
        writeChoice(pageId, action.previousChoice);
        setChoice(action.previousChoice);
        setPendingChoice(null);
        setNoteOpen(false);
      }
      setIsSubmitting(false);
      setMessage('Verification failed. Please try again.');
    }
  }

  function vote(newChoice: Choice) {
    if (!widgetReady || !widgetIdRef.current || isSubmitting) {
      return;
    }
    const previousChoice = choice;
    writeChoice(pageId, newChoice);
    setChoice(newChoice);
    setPendingChoice(newChoice);
    setNoteOpen(newChoice === 'not_helpful');
    startAction({kind: 'vote', choice: newChoice, previousChoice});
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
    setSuggestionSaved(false);
    startAction({kind: 'comment', choice, comment});
  }

  if (!enabled) {
    return null;
  }
  const selectedChoice = pendingChoice ?? choice;

  return (
    <section
      className={styles.feedback}
      aria-label="Page feedback"
      onFocusCapture={() => setFeedbackFocused(true)}
      onBlurCapture={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
          setFeedbackFocused(false);
        }
      }}>
      <div
        ref={feedbackSentinelRef}
        className={styles.sentinel}
        aria-hidden="true"
      />
      <FeedbackCard visible={nearPageEnd || feedbackFocused}>
        <span className={styles.tag}>Was this helpful?</span>
        <div className={styles.actions}>
          <button
            className={clsx(
              styles.voteBtn,
              styles.voteBtnHelpful,
              selectedChoice === 'not_helpful' && styles.voteBtnCollapsed,
            )}
            type="button"
            aria-pressed={selectedChoice === 'helpful'}
            aria-label={
              selectedChoice === 'helpful' ? 'Glad it helped!' : 'Helpful'
            }
            disabled={!widgetReady}
            onClick={() => vote('helpful')}>
            <IconAsset
              file="thumbs-up.svg"
              width={16}
              height={16}
              style={{transform: 'scaleX(-1)'}}
            />
            <span
              className={styles.voteLabel}
              data-label={
                selectedChoice === 'not_helpful'
                  ? 'collapsed'
                  : selectedChoice === 'helpful'
                    ? 'glad'
                    : 'helpful'
              }
              aria-hidden={selectedChoice === 'not_helpful'}>
              {selectedChoice === 'helpful' ? 'Glad it helped!' : 'Helpful'}
            </span>
            {selectedChoice !== 'not_helpful' &&
              helpful !== null &&
              helpful >= 10 && (
                <span className={styles.voteCount}>{helpful}</span>
              )}
          </button>
          <button
            className={clsx(
              styles.voteBtn,
              styles.voteBtnNotHelpful,
              selectedChoice === 'helpful' && styles.voteBtnCollapsed,
            )}
            type="button"
            aria-pressed={selectedChoice === 'not_helpful'}
            aria-label={
              selectedChoice === 'not_helpful'
                ? 'Tell me what was unclear'
                : 'Not helpful'
            }
            disabled={!widgetReady}
            onClick={() =>
              selectedChoice === 'not_helpful'
                ? setNoteOpen(true)
                : vote('not_helpful')
            }>
            <IconAsset file="thumbs-down.svg" width={16} height={16} />
            <span
              className={styles.voteLabel}
              data-label={
                selectedChoice === 'helpful'
                  ? 'collapsed'
                  : selectedChoice === 'not_helpful'
                    ? 'unclear'
                    : 'not-helpful'
              }
              aria-hidden={selectedChoice === 'helpful'}>
              {selectedChoice === 'not_helpful'
                ? 'Tell me what was unclear'
                : 'Not helpful'}
            </span>
          </button>
        </div>
        <div
          className={clsx(
            styles.details,
            (selectedChoice || message) && styles.detailsOpen,
          )}>
          <div className={styles.detailsInner}>
            {selectedChoice && (
              <div className={styles.followup}>
                {selectedChoice === 'helpful' && (
                  <a
                    className={styles.starLink}
                    href={repositoryUrl}
                    target="_blank"
                    rel="noopener noreferrer">
                    ★ Star on GitHub
                  </a>
                )}
                <button
                  className={styles.noteToggle}
                  type="button"
                  aria-expanded={noteOpen}
                  onClick={() => setNoteOpen(!noteOpen)}>
                  {!noteOpen && (
                    <IconAsset
                      file="pencil-2.svg"
                      width={14}
                      height={14}
                    />
                  )}
                  <span>
                    {noteOpen
                      ? 'Close note'
                      : suggestionSaved
                        ? 'Edit note'
                        : 'Add a note'}
                  </span>
                </button>
              </div>
            )}
            <div
              className={clsx(
                styles.suggestionExpansion,
                noteOpen && styles.suggestionExpansionOpen,
              )}>
              <div className={styles.suggestionClip}>
                {noteOpen && (
                  <div className={styles.suggestion}>
                    <textarea
                      className={styles.suggestionInput}
                      id="page-feedback-suggestion"
                      maxLength={500}
                      value={suggestion}
                      disabled={isSubmitting && pendingChoice === null}
                      placeholder={selectedChoice === 'not_helpful'
                        ? 'What part felt fuzzy or missing?'
                        : "Anything else you'd like us to know?"}
                      onChange={(event) => {
                        setSuggestion(event.target.value);
                        setSuggestionSaved(false);
                      }}
                    />
                    <div className={styles.suggestionFooter}>
                      <span>{suggestion.length}/500</span>
                      <button
                        className={styles.sendBtn}
                        type="button"
                        disabled={
                          !widgetReady || isSubmitting || !suggestion.trim()
                        }
                        onClick={sendSuggestion}>
                        {suggestionSaved
                          ? 'Update suggestion'
                          : 'Send suggestion'}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
            {message && (
              <span className={styles.status} role="status" aria-live="polite">
                {(message === 'Thanks for your feedback.' ||
                  message === 'Thanks for the suggestion.') && (
                  <IconAsset file="tick.svg" width={14} height={14} />
                )}
                {message}
              </span>
            )}
          </div>
        </div>
      </FeedbackCard>
      <div className={styles.turnstile} ref={widgetContainerRef} />
    </section>
  );
}
