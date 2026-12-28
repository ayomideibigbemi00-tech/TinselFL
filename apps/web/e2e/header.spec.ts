import { expect, test } from "@playwright/test";

import { SCHOOL_ADMIN, TEACHER, signIn } from "./people";

// The account controls (theme, profile, sign out) stay on the right, level with
// the logo, however many tabs and learning spaces someone has.

const WIDTHS = [1440, 1141, 1140, 820, 641, 640, 390];

for (const name of ["Header Student", TEACHER, SCHOOL_ADMIN]) {
  test(`the account controls stay at the top right for ${name}`, async ({ page }) => {
    // The widest header there is: also a Tinsel admin, who has one more tab.
    await page.route("**/api/v1/me", async (route) => {
      const response = await route.fetch();
      const body = await response.json();
      body.account.is_platform_admin = name === SCHOOL_ADMIN;
      await route.fulfill({ response, json: body });
    });
    await signIn(page, name);

    for (const width of WIDTHS) {
      await page.setViewportSize({ width, height: 700 });
      const logo = (await page.locator(".header-logo").boundingBox())!;
      const account = (await page.locator(".header-account").boundingBox())!;
      const header = (await page.locator(".header-inner").boundingBox())!;

      const gapOnRight = header.x + header.width - (account.x + account.width);
      expect(gapOnRight, `right edge at ${width}px`).toBeLessThanOrEqual(33);
      const middle = (box: { y: number; height: number }) => box.y + box.height / 2;
      expect(Math.abs(middle(logo) - middle(account)), `level at ${width}px`).toBeLessThan(6);
    }
  });
}
