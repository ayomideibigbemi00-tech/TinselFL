import type { AnchorHTMLAttributes, MouseEvent } from "react";

import { navigateTo } from "../session/paths";

/**
 * A link between signed-out pages (landing, sign-in, sign-up, privacy). A
 * plain click moves without a reload; a modified click (new tab) still works.
 */
export function PlainLink({
  href,
  onClick,
  ...rest
}: AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) {
  function click(event: MouseEvent<HTMLAnchorElement>) {
    onClick?.(event);

    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.metaKey ||
      event.ctrlKey ||
      event.shiftKey ||
      event.altKey
    ) {
      return;
    }

    event.preventDefault();
    navigateTo(href);
    window.scrollTo(0, 0);
  }

  return <a href={href} onClick={click} {...rest} />;
}
