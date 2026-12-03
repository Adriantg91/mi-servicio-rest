const tournamentGrid = document.querySelector("#tournament-grid");
const tournamentMessage = document.querySelector("#tournament-message");
const disciplineFilter = document.querySelector("#discipline-filter");
const toast = document.querySelector("#toast");
const accountStatus = document.querySelector("#account-status");

const AGE_LABELS = {
  junior: "Junior",
  senior: "Senior",
  master: "Master",
  master1: "Master 1",
  master2: "Master 2",
  master3: "Master 3",
  master4: "Master 4",
  master5: "Master 5",
  master6: "Master 6",
  master7: "Master 7",
  master8: "Master 8",
  master9: "Master 9",
};

const WEIGHT_LABELS = {
  "66_71": "66–71 kg",
  "72_77": "72–77 kg",
  "77_82": "77–82 kg",
  "83_86": "83–86 kg",
  "87_92": "87–92 kg",
  "92_96": "92–96 kg",
  over_100: "Más de 100 kg",
};

const ERROR_MESSAGES = {
  email_already_registered: "Ya existe una cuenta con ese correo.",
  fighter_age_out_of_supported_range:
    "La edad debe estar comprendida entre 14 y 80 años.",
  fighter_already_registered: "Ya estás inscrito en este torneo.",
  fighter_ineligible_for_age_category:
    "No cumples los requisitos de edad de esta categoría.",
  fighter_ineligible_for_weight_category:
    "No cumples los requisitos de peso de esta categoría.",
  fighter_role_required: "La inscripción es solo para luchadores.",
  discipline_mismatch: "La disciplina no coincide con la del torneo.",
  registration_closed: "El plazo de inscripción ya ha terminado.",
  invalid_credentials: "No encontramos una cuenta con ese correo.",
  invalid_age_category: "La categoría de edad seleccionada no es válida.",
  invalid_weight_category: "La categoría de peso seleccionada no es válida.",
  not_enough_fighters: "Se necesitan al menos dos luchadores inscritos.",
  referee_role_required: "El usuario seleccionado no tiene rol de árbitro.",
  registration_deadline_after_start:
    "El cierre de inscripción debe ser anterior al torneo.",
  tournament_not_found: "No encontramos ese torneo.",
  user_not_found: "No encontramos ese usuario.",
  match_not_found: "No encontramos ese combate.",
};

let tournaments = [];
let toastTimeout;

function element(tagName, className, text) {
  const node = document.createElement(tagName);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

function setFeedback(targetId, message, isError = false) {
  const target = document.querySelector(`#${targetId}`);
  target.textContent = message;
  target.classList.toggle("is-error", isError);
}

function showToast(message, isError = false) {
  window.clearTimeout(toastTimeout);
  toast.textContent = message;
  toast.classList.toggle("is-error", isError);
  toast.classList.add("is-visible");
  toastTimeout = window.setTimeout(() => {
    toast.classList.remove("is-visible");
  }, 4200);
}

function errorMessage(detail) {
  if (typeof detail === "string") {
    return ERROR_MESSAGES[detail] || "No se pudo completar la operación.";
  }
  return "Revisa los datos introducidos e inténtalo de nuevo.";
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });
  const payload = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(errorMessage(payload?.detail));
  }
  return payload;
}

function formatDate(value) {
  return new Intl.DateTimeFormat("es-ES", {
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(new Date(`${value}T12:00:00`));
}

function formatPrice(price, currency) {
  return new Intl.NumberFormat("es-ES", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(price);
}

function createDetail(icon, text) {
  const detail = element("p", "card-detail");
  detail.append(
    element("span", "detail-icon", icon),
    element("span", "", text),
  );
  return detail;
}

function createTournamentCard(tournament) {
  const card = element("article", "tournament-card");
  const topline = element("div", "card-topline");
  const discipline =
    tournament.discipline === "jiu_jitsu" ? "Jiu jitsu" : "Judo";
  topline.append(
    element("span", "discipline-tag", discipline),
    element(
      "span",
      "price-tag",
      formatPrice(tournament.price, tournament.currency),
    ),
  );

  const title = element("h3", "", tournament.name);
  const categoryName = AGE_LABELS[tournament.age_category] ||
    tournament.age_category;
  const categoryWeight = WEIGHT_LABELS[tournament.weight_category] ||
    tournament.weight_category;
  const category = element(
    "p",
    "category-note",
    `${categoryName} · ${categoryWeight}`,
  );
  const footer = element("div", "card-footer");
  const enrollButton = element(
    "button",
    "button button-dark card-enroll",
    localStorage.getItem("dojo-user-id")
      ? "Inscribirme →"
      : "Crear perfil →",
  );
  enrollButton.type = "button";
  enrollButton.addEventListener("click", () => enrollInTournament(tournament));
  footer.append(category, enrollButton);

  card.append(
    topline,
    title,
    createDetail("◷", `Competición · ${formatDate(tournament.start_date)}`),
    createDetail(
      "⌁",
      `Inscripción hasta ${formatDate(tournament.registration_deadline)}`,
    ),
    footer,
  );
  return card;
}

function renderTournaments() {
  tournamentGrid.replaceChildren();
  const discipline = disciplineFilter.value;
  const visible = tournaments.filter(
    (tournament) =>
      discipline === "all" || tournament.discipline === discipline,
  );
  if (visible.length === 0) {
    tournamentMessage.textContent = tournaments.length
      ? "No hay torneos de esta disciplina por ahora."
      : "Todavía no hay torneos publicados. Vuelve pronto para encontrar tu próximo desafío.";
    return;
  }
  tournamentMessage.textContent = "";
  for (const tournament of visible) {
    tournamentGrid.append(createTournamentCard(tournament));
  }
}

async function loadTournaments() {
  tournamentGrid.replaceChildren(
    element("div", "loading-state", "Cargando torneos..."),
  );
  try {
    tournaments = await request("/v1/tournaments");
    renderTournaments();
  } catch (error) {
    tournamentGrid.replaceChildren();
    tournamentMessage.textContent =
      "No se pudieron cargar los torneos. Comprueba que la API está disponible.";
    showToast(error.message, true);
  }
}

async function enrollInTournament(tournament) {
  const fighterId = localStorage.getItem("dojo-user-id");
  if (!fighterId) {
    showToast("Crea tu perfil para poder inscribirte.");
    document.querySelector("#account").scrollIntoView({ behavior: "smooth" });
    document.querySelector("#register-form [name=name]").focus({
      preventScroll: true,
    });
    return;
  }

  try {
    await request(
      `/v1/tournaments/${encodeURIComponent(tournament.id)}/registrations`,
      {
        method: "POST",
        body: JSON.stringify({ fighter_id: fighterId }),
      },
    );
    showToast(`Inscripción confirmada: ${tournament.name}.`);
  } catch (error) {
    showToast(error.message, true);
  }
}

function updateAccountStatus() {
  const userId = localStorage.getItem("dojo-user-id");
  accountStatus.replaceChildren();
  const indicator = element("span", "status-indicator");
  const label = element(
    "span",
    "",
    userId
      ? `Perfil conectado · ${userId.slice(0, 8)}`
      : "Aún no has iniciado sesión",
  );
  accountStatus.append(indicator, label);
  accountStatus.classList.toggle("is-active", Boolean(userId));

  if (userId) {
    const signOut = element("button", "sign-out-button", "Salir");
    signOut.type = "button";
    signOut.addEventListener("click", () => {
      localStorage.removeItem("dojo-user-id");
      updateAccountStatus();
      renderTournaments();
      showToast("Has cerrado sesión en este dispositivo.");
    });
    accountStatus.append(signOut);
  }
}

function formValues(form) {
  return Object.fromEntries(new FormData(form).entries());
}

document
  .querySelector("#register-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = formValues(form);
    setFeedback("register-feedback", "Creando tu perfil...");
    try {
      const user = await request("/v1/users", {
        method: "POST",
        body: JSON.stringify({
          ...values,
          weight_kg: Number(values.weight_kg),
        }),
      });
      localStorage.setItem("dojo-user-id", user.id);
      updateAccountStatus();
      renderTournaments();
      form.reset();
      setFeedback("register-feedback", "Perfil creado. ¡Nos vemos en el tatami!");
      showToast("Tu perfil está listo.");
    } catch (error) {
      setFeedback("register-feedback", error.message, true);
    }
  });

document
  .querySelector("#login-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    setFeedback("login-feedback", "Buscando tu perfil...");
    try {
      const user = await request("/v1/sessions", {
        method: "POST",
        body: JSON.stringify(formValues(form)),
      });
      localStorage.setItem("dojo-user-id", user.user_id);
      updateAccountStatus();
      renderTournaments();
      form.reset();
      setFeedback("login-feedback", "Sesión iniciada correctamente.");
      showToast("Qué bueno tenerte de vuelta.");
    } catch (error) {
      setFeedback("login-feedback", error.message, true);
    }
  });

document
  .querySelector("#tournament-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = formValues(form);
    setFeedback("tournament-feedback", "Publicando torneo...");
    try {
      const tournament = await request("/v1/admin/tournaments", {
        method: "POST",
        body: JSON.stringify({
          ...values,
          price: Number(values.price),
        }),
      });
      form.reset();
      document.querySelector(
        '#pairings-form [name="tournament_id"]',
      ).value = tournament.id;
      document.querySelector(
        '#referee-form [name="tournament_id"]',
      ).value = tournament.id;
      await loadTournaments();
      setFeedback(
        "tournament-feedback",
        `Torneo publicado. ID: ${tournament.id}`,
      );
      showToast("El torneo ya aparece en la lista.");
    } catch (error) {
      setFeedback("tournament-feedback", error.message, true);
    }
  });

document
  .querySelector("#pairings-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const tournamentId = formValues(form).tournament_id.trim();
    const results = document.querySelector("#match-results");
    setFeedback("pairings-feedback", "Generando cruces...");
    results.hidden = true;
    results.replaceChildren();
    try {
      const matches = await request(
        `/v1/admin/tournaments/${encodeURIComponent(tournamentId)}/pairings/enable`,
        { method: "POST" },
      );
      if (matches.length === 0) {
        setFeedback(
          "pairings-feedback",
          "No se han creado cruces: hacen falta al menos dos inscritos de la misma categoría.",
          true,
        );
        return;
      }
      for (const match of matches) {
        const row = element("div", "match-result");
        row.append(
          element(
            "strong",
            "",
            `${match.fighter_a_id.slice(0, 8)} vs ${match.fighter_b_id.slice(0, 8)}`,
          ),
          element("span", "", ` · ID combate: ${match.id}`),
        );
        results.append(row);
      }
      results.hidden = false;
      document.querySelector(
        '#match-referee-form [name="match_id"]',
      ).value = matches[0].id;
      setFeedback(
        "pairings-feedback",
        `${matches.length} cruce${matches.length === 1 ? "" : "s"} creado${matches.length === 1 ? "" : "s"}.`,
      );
    } catch (error) {
      setFeedback("pairings-feedback", error.message, true);
    }
  });

document
  .querySelector("#referee-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = formValues(event.currentTarget);
    setFeedback("referee-feedback", "Asignando árbitro...");
    try {
      await request(
        `/v1/admin/tournaments/${encodeURIComponent(values.tournament_id.trim())}/referees`,
        {
          method: "POST",
          body: JSON.stringify({ referee_id: values.referee_id.trim() }),
        },
      );
      setFeedback("referee-feedback", "Árbitro asignado al torneo.");
    } catch (error) {
      setFeedback("referee-feedback", error.message, true);
    }
  });

document
  .querySelector("#match-referee-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = formValues(event.currentTarget);
    setFeedback("match-referee-feedback", "Asignando árbitro...");
    try {
      await request(
        `/v1/admin/matches/${encodeURIComponent(values.match_id.trim())}/referee`,
        {
          method: "POST",
          body: JSON.stringify({ referee_id: values.referee_id.trim() }),
        },
      );
      setFeedback("match-referee-feedback", "Árbitro asignado al combate.");
    } catch (error) {
      setFeedback("match-referee-feedback", error.message, true);
    }
  });

disciplineFilter.addEventListener("change", renderTournaments);
updateAccountStatus();
loadTournaments();
