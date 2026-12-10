document.addEventListener("DOMContentLoaded", () => {
  loadDashboard();

  document
    .getElementById("add-developer")
    .addEventListener("click", addDeveloper);
  document.getElementById("add-feature").addEventListener("click", addFeature);
  document
    .getElementById("save-status")
    .addEventListener("click", updateStatus);

  document
    .getElementById("team-list")
    .addEventListener("click", handleTeamActions);
  document
    .getElementById("feature-list")
    .addEventListener("click", handleFeatureActions);
});

async function api(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.error || "Something went wrong.");
  }

  return data;
}

function escapeHTML(value) {
  return String(value).replace(
    /[&<>"']/g,
    (character) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[character],
  );
}

async function loadDashboard() {
  await Promise.all([loadHealth(), loadFeatures(), loadTeam(), loadActivity()]);
}

async function loadHealth() {
  try {
    const data = await api("/api/health");
    const status = data.system_status || "online";

    document.getElementById("api-status").textContent =
      status.charAt(0).toUpperCase() + status.slice(1);

    document.getElementById("sidebar-api-status").textContent =
      status.charAt(0).toUpperCase() + status.slice(1);

    document.getElementById("top-status-text").textContent =
      status.charAt(0).toUpperCase() + status.slice(1);

    document.getElementById("system-status-select").value = status;

    const color =
      status === "online"
        ? "#28c98b"
        : status === "maintenance"
          ? "#e99a36"
          : "#e05252";

    document.getElementById("sidebar-dot").style.background = color;
    document.getElementById("top-status-dot").style.background = color;
  } catch (error) {
    document.getElementById("api-status").textContent = "Unavailable";
    document.getElementById("sidebar-api-status").textContent = "Unavailable";
    document.getElementById("top-status-text").textContent = "Unavailable";
  }
}

// FEATURES

async function loadFeatures() {
  try {
    const data = await api("/api/features");

    document.getElementById("feature-count").textContent = data.total;

    const container = document.getElementById("feature-list");
    container.innerHTML = "";

    if (data.features.length === 0) {
      container.innerHTML = '<p class="loading-text">No features yet.</p>';
      return;
    }

    data.features.forEach((feature) => {
      const statusClass =
        feature.status === "Completed"
          ? "completed"
          : feature.status === "Not Started"
            ? "not-started"
            : "progress";

      container.innerHTML += `
                <div class="feature-item">
                    <div class="feature-info">
                        <h5>${escapeHTML(feature.name)}</h5>
                        <p>${escapeHTML(feature.description)}</p>
                        <div class="feature-developer">
                            Developer: ${escapeHTML(feature.developer)}
                        </div>
                    </div>

                    <div class="feature-actions">
                        <span class="feature-status ${statusClass}">
                            ${escapeHTML(feature.status)}
                        </span>
                        <button class="small-btn edit-btn" data-id="${feature.id}">Edit</button>
                        <button class="small-btn delete-btn" data-id="${feature.id}">Delete</button>
                    </div>
                </div>
            `;
    });
  } catch (error) {
    document.getElementById("feature-list").innerHTML =
      `<p class="loading-text">${escapeHTML(error.message)}</p>`;
  }
}

async function addFeature() {
  const name = prompt("Enter the feature name:");
  if (name === null) return;

  const description = prompt("Enter the feature description:");
  if (description === null) return;

  const developer = prompt("Enter the developer's name:");
  if (developer === null) return;

  try {
    await api("/api/features", {
      method: "POST",
      body: JSON.stringify({
        name,
        description,
        developer,
        status: "Not Started",
      }),
    });

    await loadFeatures();
    await loadActivity();
    alert("Feature added successfully!");
  } catch (error) {
    alert(error.message);
  }
}

async function handleFeatureActions(event) {
  const id = event.target.dataset.id;

  if (!id) return;

  if (event.target.classList.contains("edit-btn")) {
    const result = await api("/api/features");
    const feature = result.features.find((item) => item.id == id);

    if (!feature) return;

    const name = prompt("Feature name:", feature.name);
    if (name === null) return;

    const description = prompt("Description:", feature.description);
    if (description === null) return;

    const developer = prompt("Assigned developer:", feature.developer);
    if (developer === null) return;

    const status = prompt(
      "Status: Not Started, In Progress, or Completed",
      feature.status,
    );

    if (status === null) return;

    try {
      await api(`/api/features/${id}`, {
        method: "PUT",
        body: JSON.stringify({ name, description, developer, status }),
      });

      await loadFeatures();
      await loadActivity();
      alert("Feature updated!");
    } catch (error) {
      alert(error.message);
    }
  }

  if (event.target.classList.contains("delete-btn")) {
    if (!confirm("Are you sure you want to delete this feature?")) return;

    try {
      await api(`/api/features/${id}`, { method: "DELETE" });
      await loadFeatures();
      await loadActivity();
      alert("Feature deleted!");
    } catch (error) {
      alert(error.message);
    }
  }
}

// TEAM MEMBERS

async function loadTeam() {
  try {
    const data = await api("/api/team");

    document.getElementById("team-count").textContent = data.total;

    const container = document.getElementById("team-list");
    container.innerHTML = "";

    if (data.team.length === 0) {
      container.innerHTML = '<p class="loading-text">No team members yet.</p>';
      return;
    }

    data.team.forEach((member) => {
      const initials = member.name
        .split(" ")
        .map((word) => word[0])
        .join("")
        .substring(0, 2)
        .toUpperCase();

      container.innerHTML += `
                <div class="team-member">
                    <div class="team-avatar">${escapeHTML(initials)}</div>
                    <h5>${escapeHTML(member.name)}</h5>
                    <p>${escapeHTML(member.role)}</p>

                    <div class="team-actions">
                        <button class="small-btn edit-btn" data-id="${member.id}">Edit</button>
                        <button class="small-btn delete-btn" data-id="${member.id}">Remove</button>
                    </div>
                </div>
            `;
    });
  } catch (error) {
    document.getElementById("team-list").innerHTML =
      `<p class="loading-text">${escapeHTML(error.message)}</p>`;
  }
}

async function addDeveloper() {
  const name = prompt("Enter the developer's name:");
  if (name === null) return;

  const role = prompt("Enter the developer's role:");
  if (role === null) return;

  try {
    await api("/api/team", {
      method: "POST",
      body: JSON.stringify({ name, role }),
    });

    await loadTeam();
    await loadActivity();
    alert("Developer added successfully!");
  } catch (error) {
    alert(error.message);
  }
}

async function handleTeamActions(event) {
  const id = event.target.dataset.id;

  if (!id) return;

  if (event.target.classList.contains("edit-btn")) {
    const result = await api("/api/team");
    const member = result.team.find((item) => item.id == id);

    if (!member) return;

    const name = prompt("Developer name:", member.name);
    if (name === null) return;

    const role = prompt("Developer role:", member.role);
    if (role === null) return;

    try {
      await api(`/api/team/${id}`, {
        method: "PUT",
        body: JSON.stringify({ name, role }),
      });

      await loadTeam();
      await loadFeatures();
      await loadActivity();
      alert("Developer updated!");
    } catch (error) {
      alert(error.message);
    }
  }

  if (event.target.classList.contains("delete-btn")) {
    if (!confirm("Remove this developer from the team?")) return;

    try {
      await api(`/api/team/${id}`, { method: "DELETE" });
      await loadTeam();
      await loadActivity();
      alert("Developer removed!");
    } catch (error) {
      alert(error.message);
    }
  }
}

// SYSTEM STATUS

async function updateStatus() {
  const status = document.getElementById("system-status-select").value;

  try {
    await api("/api/status", {
      method: "PUT",
      body: JSON.stringify({ status }),
    });

    await loadHealth();
    await loadActivity();

    alert("System status updated successfully!");
  } catch (error) {
    alert(error.message);
  }
}

// ACTIVITY FEED

async function loadActivity() {
  try {
    const data = await api("/api/activity");

    document.getElementById("activity-count").textContent = data.total;

    const container = document.getElementById("activity-list");
    container.innerHTML = "";

    if (data.activity.length === 0) {
      container.innerHTML = '<p class="loading-text">No activity yet.</p>';
      return;
    }

    data.activity.forEach((item) => {
      const initials = item.developer
        .split(" ")
        .map((word) => word[0])
        .join("")
        .substring(0, 2)
        .toUpperCase();

      container.innerHTML += `
                <div class="activity-item">
                    <div class="activity-avatar">${escapeHTML(initials)}</div>
                    <div>
                        <p><strong>${escapeHTML(item.developer)}</strong>
                        ${escapeHTML(item.action)}</p>
                        <small>${escapeHTML(item.time)}</small>
                    </div>
                </div>
            `;
    });
  } catch (error) {
    document.getElementById("activity-list").innerHTML =
      '<p class="loading-text">Unable to load activity.</p>';
  }
}
