import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { ME, fakeFetch } from "../test/fakeApi";
import { renderAs } from "../test/render";
import { SchoolPage } from "./SchoolPage";

const greenfield = {
  institution_id: "greenfield",
  name: "Greenfield Secondary School",
  kind: "school",
  status: "active",
};

describe("SchoolPage", () => {
  it("tells a suspended student, and does not offer to rejoin", async () => {
    fakeFetch({
      "GET /api/v1/me": {
        ...ME,
        memberships: [
          ...ME.memberships,
          {
            membership_id: "m2",
            account_id: "ada",
            institution_id: "greenfield",
            role: "student",
            status: "suspended",
            class_level: "jss1",
            requested_class_level: "",
          },
        ],
      },
      "GET /api/v1/schools": [greenfield],
    });
    renderAs(<SchoolPage />);

    expect(await screen.findByText("Suspended by your school")).toBeInTheDocument();
    expect(screen.getByText(/keep learning on your own/)).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("School name"), "green");
    expect(screen.queryByRole("button", { name: "Ask to join" })).toBeNull();
  });

  it("asks to join a listed school", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/schools": [greenfield],
      "POST /api/v1/schools/greenfield/join-requests": {
        membership_id: "m2",
        account_id: "ada",
        institution_id: "greenfield",
        role: "student",
        status: "pending",
      },
    });
    renderAs(<SchoolPage />);

    await userEvent.type(await screen.findByLabelText("School name"), "green");
    await userEvent.click(await screen.findByRole("button", { name: "Ask to join" }));

    expect(await screen.findByText(/Request sent to Greenfield/)).toBeInTheDocument();
    expect(calls.some((call) => call.method === "POST")).toBe(true);
  });

  it("joins straight away with an invite code and switches to the school", async () => {
    const membership = {
      membership_id: "m2",
      account_id: "ada",
      institution_id: "greenfield",
      role: "student",
      status: "active",
    } as const;
    let joined = false;
    const calls = fakeFetch({
      "GET /api/v1/me": () =>
        joined ? { ...ME, memberships: [...ME.memberships, membership] } : ME,
      "GET /api/v1/schools": [greenfield],
      "POST /api/v1/me/invite-codes/redeem": () => {
        joined = true;
        return membership;
      },
    });
    renderAs(<SchoolPage />);

    await userEvent.type(await screen.findByLabelText("Invite code"), "abcd-efgh");
    await userEvent.click(screen.getByRole("button", { name: "Join" }));

    expect(await screen.findByText(/joined Greenfield Secondary School/)).toBeInTheDocument();
    expect(calls.find((call) => call.method === "POST")?.body).toEqual({ code: "abcd-efgh" });
    expect(localStorage.getItem("tinsel.institution")).toBe("greenfield");
  });

  it("shows the API's reason when a code is refused", async () => {
    fakeFetch({
      "GET /api/v1/me": ME,
      "GET /api/v1/schools": [],
      "POST /api/v1/me/invite-codes/redeem": () =>
        new Response(JSON.stringify({ detail: "Invite code has expired" }), { status: 409 }),
    });
    renderAs(<SchoolPage />);

    await userEvent.type(await screen.findByLabelText("Invite code"), "OLD1-CODE");
    await userEvent.click(screen.getByRole("button", { name: "Join" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Invite code has expired");
  });

  it("sends the chosen class with a join request and shows it", async () => {
    const calls = fakeFetch({
      "GET /api/v1/me": {
        ...ME,
        memberships: [{ ...ME.memberships[0], class_level: "jss2" }],
      },
      "GET /api/v1/schools": [greenfield],
      "POST /api/v1/schools/greenfield/join-requests": {
        membership_id: "m2",
        account_id: "ada",
        institution_id: "greenfield",
        role: "student",
        status: "pending",
        class_level: "",
        requested_class_level: "jss3",
      },
    });
    renderAs(<SchoolPage />);

    // Starts from the independent class.
    const select = await screen.findByLabelText("Your class at this school");
    expect(select).toHaveValue("jss2");

    await userEvent.selectOptions(select, "jss3");
    await userEvent.type(screen.getByLabelText("School name"), "green");
    await userEvent.click(await screen.findByRole("button", { name: "Ask to join" }));

    expect(await screen.findByText(/Request sent/)).toBeInTheDocument();
    expect(calls.find((call) => call.method === "POST")?.body).toEqual({
      class_level: "jss3",
    });
  });
});
