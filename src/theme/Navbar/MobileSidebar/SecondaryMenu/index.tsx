import React from 'react';
import OriginalSecondaryMenu from '@theme-original/Navbar/MobileSidebar/SecondaryMenu';
import SearchBar from '@theme/SearchBar';

export default function SecondaryMenu() {
  return (
    <>
      <SearchBar mobileSidebar />
      <OriginalSecondaryMenu />
    </>
  );
}
