import { useState } from "react";
import { Button, Card, Modal, ThemeToggle, Toast } from "./ui";
import { request } from "./api";
export default function Settings({
  user
}) {
  const [del, confirm] = useState(false),
    [msg, say] = useState("");
  async function save(e, path, method) {
    e.preventDefault();
    const f = e.currentTarget;
    try {
      await request("/api/account" + path, {
        method,
        body: JSON.stringify(Object.fromEntries(new FormData(f)))
      });
      if (method === "DELETE") location.replace("/");else {
        say("Changes saved.");
        if (path) f.reset();
      }
    } catch (ex) {
      say(ex.message);
    }
  }
  return <>
    <h1>Account settings</h1>
    <div className="grid">
      <Card>
        <h2>Profile</h2>
        <form onSubmit={e => save(e, "", "PATCH")}>
          <label>Display name<input name="display_name" required maxLength={80} defaultValue={user.display_name} />
          </label>
          <Button type="submit">Save name</Button>
        </form>
        <h3>Appearance</h3>
        <ThemeToggle />
      </Card>
      <Card>
        <h2>Change password</h2>
        <form onSubmit={e => save(e, "/password", "POST")}>
          <label>Current password<input type="password" name="current_password" required autoComplete="current-password" />
          </label>
          <label>New password<input type="password" name="new_password" required minLength={8} maxLength={128} autoComplete="new-password" />
          </label>
          <Button type="submit">Change password</Button>
        </form>
      </Card>
    </div>
    <Card>
      <h2>Your data</h2>
      <div className="row">
        <a download="pathwise-data.json" href="/api/account/export">Download my data as JSON</a>
        <Button onClick={() => confirm(true)}>Delete account</Button>
      </div>
    </Card>{del && <Modal title="Permanently delete account?" onClose={() => confirm(false)}>
    <form onSubmit={e => save(e, "", "DELETE")}>
      <p>This deletes your plans, notes, activity and sessions.</p>
      <label>Confirm password<input required type="password" name="current_password" autoComplete="current-password" />
      </label>
      <Button type="submit">Delete my account</Button>
      <Toast message={msg} />
    </form>
    </Modal>}<Toast message={msg} />
    </>;
}
