import { useLayoutEffect, type RefObject } from 'react';

/** Keeps the real height of an element in a CSS variable, for whatever has to stay clear of it. */
export function useHeight(ref: RefObject<HTMLElement | null>, name: `--${string}`, ready = true) {
  useLayoutEffect(() => {
    const e = ref.current;
    if (!e) return;
    const root = document.documentElement;
    const measure = () => root.style.setProperty(name, `${e.offsetHeight}px`);
    measure();
    const watch = new ResizeObserver(measure);
    watch.observe(e);
    return () => {
      watch.disconnect();
      root.style.removeProperty(name);
    };
  }, [ref, name, ready]);
}

/**
 * Keeps how far the top of a page's own footer is from the bottom of the screen. The page can have a gap below it,
 * or be moved, so the height of the footer alone is not enough to stay clear of it.
 */
export function useFooterSpace(page: RefObject<HTMLElement | null>) {
  // A page that is moved is drawn again, but its size stays the same. So this runs every time.
  useLayoutEffect(() => measureFooter(page.current));
  useLayoutEffect(() => {
    const e = page.current;
    if (!e) return;
    const again = () => measureFooter(e);
    // When the footer grows, either the page grows or the part that scrolls gets smaller.
    const watch = new ResizeObserver(again);
    watch.observe(e);
    watch.observe(e.querySelector('.panel-body')!);
    addEventListener('resize', again);
    return () => {
      watch.disconnect();
      removeEventListener('resize', again);
      document.documentElement.style.removeProperty('--panel-footer');
    };
  }, [page]);
}
function measureFooter(page: HTMLElement | null) {
  const footer = page?.querySelector<HTMLElement>('.panel-footer');
  const space = footer?.offsetHeight ? Math.ceil(innerHeight - footer.getBoundingClientRect().top) : 0;
  document.documentElement.style.setProperty('--panel-footer', `${Math.max(0, space)}px`);
}
