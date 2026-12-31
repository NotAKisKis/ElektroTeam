(async function () {
  const loginBox = document.getElementById("login-box");
  const panel = document.getElementById("admin-panel");
  const form = document.getElementById("login-form");
  const error = document.getElementById("login-error");

  function show(session) {
    const staff = Boolean(session && session.is_staff);
    csrfToken = session ? session.csrf_token : "";
    loginBox.hidden = staff;
    panel.hidden = !staff;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    error.textContent = "";
    try {
      const session = await request("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          username: form.elements["username"].value.trim(),
          password: form.elements["password"].value,
        }),
      });
      form.reset();
      show(session);
      if (!session.is_staff) error.textContent = "This account has no admin access.";
    } catch (err) {
      error.textContent = err.status === 401
        ? "Wrong username or password."
        : "Could not sign in. Try again later.";
    }
  });

  document.getElementById("logout-btn").addEventListener("click", async () => {
    try {
      await request("/api/auth/logout", { method: "POST" });
      show(null);
    } catch (err) {
      alert("Could not sign out. Reload the page and try again.");
    }
  });

  try {
    show(await request("/api/auth/me"));
  } catch (err) {
    show(null);
  }
})();
