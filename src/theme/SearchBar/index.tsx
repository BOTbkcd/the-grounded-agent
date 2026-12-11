import React, {useSyncExternalStore} from 'react';
import OriginalSearchBar from '@theme-original/SearchBar';

const mobileViewportQuery = '(max-width: 996px)';

function subscribeToViewportChange(callback: () => void) {
  const query = window.matchMedia(mobileViewportQuery);
  query.addEventListener('change', callback);
  return () => query.removeEventListener('change', callback);
}

function getIsMobileViewport() {
  return window.matchMedia(mobileViewportQuery).matches;
}

type SearchBarProps = {
  mobileSidebar?: boolean;
};

export default function SearchBar({mobileSidebar = false}: SearchBarProps) {
  const isMobileViewport = useSyncExternalStore(
    subscribeToViewportChange,
    getIsMobileViewport,
    () => false,
  );
  const shouldRender = mobileSidebar
    ? isMobileViewport
    : !isMobileViewport;

  return shouldRender ? <OriginalSearchBar /> : null;
}
