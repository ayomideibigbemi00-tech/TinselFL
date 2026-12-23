import { expect, test } from "@playwright/test";

import { SCHOOL_ADMIN, SCHOOL_NAME, TEACHER, apiAs, signIn } from "./people";

// The pilot's main path, in order: a student joins the school with a code,
// learns, answers and reports a question; their teacher sees the class, the
// student and the report, confirms the class and closes the report.
// Each browser project (phone, desktop) uses its own student.

test.describe.configure({ mode: "serial" });

let student = "";
let reportedPrompt = "";

test.beforeAll(({}, testInfo) => {
  student = `Pilot Student ${testInfo.project.name}`;
});

test("a student joins the school with a code and picks a class", async ({
  page,
  request,
}) => {
  const code = await apiAs<{ code: string }>(
    request,
    SCHOOL_ADMIN,
    "POST",
    "/api/v1/invite-codes",
    { role: "student", valid_days: 7 },
  );

  await signIn(page, student);
  await page.goto("/school");
  await page.getByRole("textbox", { name: "Invite code" }).fill(code.code);
  await page.getByRole("button", { name: "Join", exact: true }).click();
  await expect(page.getByText(`You've joined ${SCHOOL_NAME}.`)).toBeVisible();

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Which class are you in?" })).toBeVisible();
  await page.getByRole("combobox", { name: "Class" }).selectOption({ label: "JSS1" });
  await expect(page.getByText("Recommended next")).toBeVisible();
  await expect(page.getByRole("link", { name: /^Start / })).toBeVisible();
});

test("the student answers a question and reports it", async ({ page }) => {
  await signIn(page, student);
  await page.getByRole("link", { name: /^Start / }).click();
  await page.getByText("Evaluation first").click();
  await page.getByRole("button", { name: "Start the evaluation" }).click();

  const question = page.locator("form.question");
  await expect(question.getByRole("heading", { level: 2 })).toBeVisible();
  reportedPrompt = (await question.getByRole("heading", { level: 2 }).innerText()).trim();

  const choices = question.locator("label.choice");
  if (await choices.count()) {
    await choices.first().click();
  } else {
    await question.getByLabel("Your answer").fill("7");
  }
  await question.getByRole("button", { name: "Check answer" }).click();
  await expect(question.locator(".result")).toBeVisible();

  await page.getByRole("button", { name: "Report a problem with this question" }).click();
  await page.getByRole("radio", { name: "The question is confusing" }).check();
  await page.getByLabel("Tell us more (optional)").fill("End-to-end test report");
  await page.getByRole("button", { name: "Send report" }).click();
  await expect(page.getByText("Your teacher will check it.")).toBeVisible();

  await page.goto("/progress");
  await expect(page.getByRole("heading", { level: 1, name: "Your progress" })).toBeVisible();
  await expect(page.getByText("New this week")).toBeVisible();
});

test("the teacher sees the class, the student and the report", async ({ page }) => {
  await signIn(page, TEACHER);
  await page.goto("/");
  await expect(page).toHaveURL(/\/teach$/);
  await expect(page.getByRole("heading", { name: "Your classes" })).toBeVisible();

  await page.getByRole("link", { name: /JSS1/ }).first().click();
  const row = page.locator("a.student-row", { hasText: student });
  await expect(row).toContainText("class not confirmed");
  await row.click();
  await expect(page.getByRole("heading", { name: student })).toBeVisible();

  await page.goto("/classes");
  await page.getByRole("button", { name: `Confirm class for ${student}` }).click();
  await expect(
    page.getByRole("button", { name: `Confirm class for ${student}` }),
  ).toHaveCount(0);

  await page.goto("/teach/reports");
  const report = page.locator(".report-item", { hasText: reportedPrompt }).filter({
    hasText: "End-to-end test report",
  });
  await expect(report).toBeVisible();
  await expect(report).toContainText("The question is confusing");
  await expect(report).not.toContainText(student);
  await report.getByRole("button", { name: "No change needed" }).click();
  await expect(report).toHaveCount(0);

  await page.getByRole("tab", { name: "Closed" }).click();
  await expect(
    page.locator(".report-item", { hasText: "End-to-end test report" }).first(),
  ).toContainText("No change needed");
});

test("the school admin reads the activity log, then deletes the student", async ({
  page,
}) => {
  await signIn(page, SCHOOL_ADMIN);
  await page.goto("/school-admin");
  await page.getByRole("link", { name: "See the log" }).click();
  await expect(page.getByRole("heading", { name: "Activity log" })).toBeVisible();
  await expect(
    page.getByText(`${TEACHER} opened ${student}'s record`).first(),
  ).toBeVisible();

  await page.goto("/classes");
  await page.getByRole("button", { name: `Delete ${student}'s data` }).click();
  await page.getByLabel(`Type ${student} to confirm`).fill(student);
  await page.getByRole("button", { name: "Delete data", exact: true }).click();
  await expect(page.getByText(`${student}'s data in this school was deleted.`)).toBeVisible();
  await expect(page.getByText(student, { exact: true })).toHaveCount(0);

  await page.goto("/school-admin/activity");
  await expect(
    page.getByText(`${SCHOOL_ADMIN} deleted a student's data`).first(),
  ).toBeVisible();
  await expect(page.getByText(student)).toHaveCount(0);

  // The student is out of the school but still learns on their own.
  await page.getByRole("button", { name: "Sign out" }).click();
  await signIn(page, student);
  await expect(page.getByRole("heading", { name: "Which class are you in?" })).toBeVisible();
});

test("Tinsel Independent still teaches Maths to a new learner", async ({ page }) => {
  await signIn(page, `Independent Learner ${test.info().project.name}`);
  await expect(page.getByRole("heading", { name: "Which class are you in?" })).toBeVisible();
  await page.getByRole("combobox", { name: "Class" }).selectOption({ label: "JSS1" });
  await expect(page.getByText("Recommended next")).toBeVisible();
  await page.goto("/learn");
  await expect(page.getByRole("heading", { name: "Choose what to study" })).toBeVisible();
  await expect(page.locator("a.concept-row").first()).toBeVisible();
});
