<script setup>
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useStore } from "vuex";

const router = useRouter();
const store = useStore();

const classes = ref([]);
const joinCode = ref("");
const isLoading = ref(false);
const isJoining = ref(false);
const leavingClassId = ref(null);
const confirmingClassId = ref(null);
const loadError = ref("");
const joinError = ref("");
const leaveError = ref("");
const successMessage = ref("");

const isBusy = computed(
  () => isLoading.value || isJoining.value || leavingClassId.value !== null,
);

async function requestClasses(path = "", options = {}) {
  const response = await fetch(`http://127.0.0.1:5000/api/classes${path}`, {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${store.state.auth.accessToken}`,
    },
  });

  if (response.status === 401) {
    store.commit("auth/CLEAR_AUTH");
    await router.replace("/login");
    throw new Error("Your session has expired. Please log in again.");
  }

  const data = await response.json();

  if (!response.ok) {
    const validationMessage = Object.values(data.messages || {})
      .flat()
      .find((message) => typeof message === "string");

    throw new Error(
      validationMessage || data.error || "Could not complete the request.",
    );
  }

  return data;
}

async function loadClasses() {
  if (isBusy.value) return;

  isLoading.value = true;
  loadError.value = "";

  try {
    const data = await requestClasses();
    classes.value = data.classes;
  } catch (error) {
    loadError.value =
      error instanceof Error ? error.message : "Could not load classes.";
  } finally {
    isLoading.value = false;
  }
}

async function joinClass() {
  if (isBusy.value) return;

  joinError.value = "";
  leaveError.value = "";
  successMessage.value = "";
  confirmingClassId.value = null;

  const code = joinCode.value.trim().toUpperCase();

  if (!/^[A-Z0-9]{8}$/.test(code)) {
    joinError.value = "Enter the 8-character code given by your teacher.";
    return;
  }

  let refreshNeeded = false;
  isJoining.value = true;

  try {
    const data = await requestClasses("/join", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ join_code: code }),
    });

    joinCode.value = "";
    successMessage.value = `You joined ${data.classroom.name}.`;
    refreshNeeded = Boolean(loadError.value);

    if (
      !classes.value.some((classroom) => classroom.id === data.classroom.id)
    ) {
      classes.value = [data.classroom, ...classes.value];
    }
  } catch (error) {
    joinError.value =
      error instanceof Error ? error.message : "Could not join class.";
  } finally {
    isJoining.value = false;
  }

  if (refreshNeeded) {
    await loadClasses();
  }
}

function confirmLeave(classroomId) {
  if (isBusy.value) return;

  confirmingClassId.value = classroomId;
  leaveError.value = "";
  successMessage.value = "";
}

async function leaveClass(classroom) {
  if (isBusy.value || confirmingClassId.value !== classroom.id) {
    return;
  }

  leavingClassId.value = classroom.id;
  leaveError.value = "";
  successMessage.value = "";

  try {
    await requestClasses(`/${classroom.id}/membership`, {
      method: "DELETE",
    });

    classes.value = classes.value.filter((item) => item.id !== classroom.id);

    confirmingClassId.value = null;
    successMessage.value = `You left ${classroom.name}. Your learning history is saved.`;
  } catch (error) {
    leaveError.value =
      error instanceof Error ? error.message : "Could not leave class.";
  } finally {
    leavingClassId.value = null;
  }
}

onMounted(loadClasses);
</script>

<template>
  <section class="student-classes" aria-labelledby="student-classes-heading">
    <section class="join-card" aria-labelledby="join-class-heading">
      <div class="join-card-heading">
        <span class="join-icon" aria-hidden="true">
          <svg width="34" height="34" viewBox="0 0 48 48" fill="none">
            <circle cx="18" cy="18" r="10" fill="currentColor" />
            <circle cx="18" cy="18" r="3" fill="var(--surface-color, white)" />
            <path d="M12 26 4 34v9h8v-6h6v-6l4-4" fill="currentColor" />
            <path
              d="m33 9 4-5m0 14h7m-15-13V1"
              stroke="#facc15"
              stroke-width="4"
              stroke-linecap="round"
            />
          </svg>
        </span>

        <div>
          <h2 id="join-class-heading">Join a class</h2>
          <p class="join-description">
            Teacher-er code diye tomar classroom-e join koro.
          </p>
        </div>
      </div>

      <form class="join-form" @submit.prevent="joinClass">
        <label for="class-join-code">Class code</label>

        <div class="form-row">
          <input
            id="class-join-code"
            v-model="joinCode"
            type="text"
            placeholder="Example: A7K9M2PX"
            autocomplete="off"
            autocapitalize="characters"
            :spellcheck="false"
            :disabled="isBusy"
            required
          />

          <button type="submit" :disabled="isBusy">
            {{ isJoining ? "Joining..." : "Join class" }}
            <span v-if="!isJoining" aria-hidden="true"> →</span>
          </button>
        </div>

        <p v-if="joinError" class="error-message" role="alert">
          {{ joinError }}
        </p>
      </form>

      <p v-if="successMessage" class="success-message" role="status">
        {{ successMessage }}
      </p>

      <div class="join-note">
        <span class="info-icon" aria-hidden="true">i</span>
        <p>
          Teacher-er code diye join korle tini tomar quiz progress dekhte
          parben.
        </p>
      </div>
    </section>

    <section class="joined-panel" aria-labelledby="student-classes-heading">
      <header class="joined-heading">
        <h2 id="student-classes-heading">Your joined classes</h2>

        <span v-if="!isLoading && !loadError" class="class-count">
          {{ classes.length }}
          {{ classes.length === 1 ? "class" : "classes" }}
        </span>
      </header>

      <p v-if="leaveError" class="error-message leave-error" role="alert">
        {{ leaveError }}
      </p>

      <div class="class-list" :aria-busy="isLoading || leavingClassId !== null">
        <p v-if="isLoading" class="status-message list-state" role="status">
          Loading your classes...
        </p>

        <div v-else-if="loadError" class="list-state">
          <p class="error-message" role="alert">{{ loadError }}</p>

          <button
            type="button"
            class="retry-button"
            :disabled="isBusy"
            @click="loadClasses"
          >
            Try again
          </button>
        </div>

        <div v-else-if="classes.length === 0" class="list-state empty-classes">
          <span class="empty-class-icon" aria-hidden="true">▤</span>
          <h3>Your classroom journey starts here</h3>
          <p class="status-message">
            You have not joined a class yet. You can still use the tutor and
            quizzes.
          </p>
        </div>

        <ul v-else>
          <li
            v-for="classroom in classes"
            :key="classroom.id"
            class="class-card"
          >
            <div class="class-card-top">
              <svg
                class="class-books"
                width="80"
                height="60"
                viewBox="0 0 96 72"
                fill="none"
                aria-hidden="true"
              >
                <path d="m10 46 52-9 25 12-52 11z" fill="#e8aa05" />
                <path d="m10 46 25 12v9L10 55z" fill="#facc15" />
                <path d="m35 58 52-9v9l-52 9z" fill="#d39a00" />
                <path d="m15 33 50-8 20 10-50 9z" fill="#fff" />
                <path d="m35 44 50-9v7l-50 9z" fill="#dbeafe" />
                <path d="m9 23 51-9 27 13-51 10z" fill="#4d8dff" />
                <path d="m9 23 27 14v10L9 33z" fill="#1d4ed8" />
                <path d="m36 37 51-10v10L36 47z" fill="#1642c0" />
                <path d="m62 43 9-2v20l-4-3-5 5z" fill="#facc15" />
              </svg>

              <span class="joined-badge">
                <span aria-hidden="true">✓</span>
                Joined
              </span>
            </div>

            <div class="class-row">
              <span class="teacher-avatar" aria-hidden="true">
                {{
                  (classroom.teacher_name || "Teacher").charAt(0).toUpperCase()
                }}
              </span>

              <div class="class-info">
                <strong>{{ classroom.name }}</strong>
                <small>
                  Teacher: {{ classroom.teacher_name || "Teacher" }}
                </small>
              </div>
            </div>

            <footer class="class-card-footer">
              <button
                type="button"
                class="leave-button"
                :disabled="isBusy"
                :aria-label="`Leave ${classroom.name}`"
                @click="confirmLeave(classroom.id)"
              >
                Leave class
              </button>
            </footer>

            <div
              v-if="confirmingClassId === classroom.id"
              class="leave-confirmation"
            >
              <p>
                Leave {{ classroom.name }}? Ei class-er maddhome teacher ar
                tomar progress dekhte parben na. Tomar quiz ar chat history
                saved thakbe.
              </p>

              <div class="confirmation-actions">
                <button
                  type="button"
                  class="leave-button"
                  :disabled="isBusy"
                  @click="leaveClass(classroom)"
                >
                  {{
                    leavingClassId === classroom.id
                      ? "Leaving..."
                      : "Yes, leave"
                  }}
                </button>

                <button
                  type="button"
                  class="cancel-button"
                  :disabled="isBusy"
                  @click="confirmingClassId = null"
                >
                  Cancel
                </button>
              </div>
            </div>
          </li>
        </ul>
      </div>
    </section>
  </section>
</template>

<style scoped>
.student-classes {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  padding: 1.5rem;
  background: var(--surface-color);
}

h2 {
  margin: 0;
  color: var(--text-primary);
  font-size: 1.15rem;
}

.intro,
.status-message {
  color: var(--text-secondary);
  font-size: 0.9rem;
  line-height: 1.6;
}

.intro {
  margin: 0.65rem 0 1.25rem;
}

.join-form {
  display: grid;
  gap: 0.65rem;
}

label {
  color: var(--text-primary);
  font-size: 0.9rem;
  font-weight: 700;
}

.form-row {
  display: flex;
  gap: 0.75rem;
}

input,
button {
  font: inherit;
}

input {
  flex: 1;
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  border: 1px solid var(--border-color);
  border-radius: 0.7rem;
  padding: 0.85rem 0.9rem;
  background: var(--page-background);
  color: var(--text-primary);
}

button {
  border: 0;
  border-radius: 0.7rem;
  padding: 0.85rem 1rem;
  background: var(--accent-color);
  color: var(--surface-color);
  cursor: pointer;
  font-weight: 700;
  white-space: nowrap;
  transition:
    background-color 0.2s ease,
    transform 0.2s ease;
}

button:hover:not(:disabled) {
  background: var(--accent-hover);
}

button:active:not(:disabled) {
  transform: scale(0.97);
}

input:focus-visible,
button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

.error-message,
.success-message {
  margin: 0;
  font-size: 0.9rem;
  line-height: 1.6;
}

.error-message {
  color: #dc2626;
}

.success-message {
  margin-top: 0.75rem;
  color: var(--accent-color);
}

.leave-error {
  margin-top: 0.75rem;
}

.class-list {
  margin-top: 1.25rem;
}

.status-message {
  margin: 0;
}

.retry-button {
  margin-top: 0.75rem;
}

ul {
  display: grid;
  gap: 0.65rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 0.75rem;
  padding: 0.9rem;
  background: var(--page-background);
  color: var(--text-primary);
}

.class-row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.class-icon {
  color: var(--accent-color);
}

.class-info {
  flex: 1;
  min-width: 0;
}

.class-info strong {
  display: block;
  overflow-wrap: anywhere;
}

.class-info small {
  display: block;
  margin-top: 0.3rem;
  color: var(--text-secondary);
  overflow-wrap: anywhere;
}

.leave-button {
  border: 1px solid #dc2626;
  background: transparent;
  color: #dc2626;
}

.leave-button:hover:not(:disabled) {
  background: rgb(220 38 38 / 10%);
}

.cancel-button {
  border: 1px solid var(--border-color);
  background: var(--surface-color);
  color: var(--text-primary);
}

.cancel-button:hover:not(:disabled) {
  background: var(--page-background);
}

.leave-confirmation {
  margin-top: 0.85rem;
  border-top: 1px solid var(--border-color);
  padding-top: 0.85rem;
}

.leave-confirmation p {
  margin: 0 0 0.75rem;
  color: var(--text-secondary);
  font-size: 0.9rem;
  line-height: 1.6;
}

.confirmation-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
}

@media (max-width: 540px) {
  .student-classes {
    padding: 1rem;
  }

  .form-row {
    flex-direction: column;
  }

  .class-row {
    flex-wrap: wrap;
  }

  .class-row > .leave-button {
    width: 100%;
  }
}

button {
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.join-form button {
  color: #fff;
}

.join-form button:hover:not(:disabled) {
  background: var(--accent-hover);
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.leave-button:hover:not(:disabled) {
  background: rgb(220 38 38 / 10%);
  box-shadow: 0 0.6rem 1rem rgb(220 38 38 / 20%);
  transform: translateY(-2px);
}

.join-form button:active:not(:disabled),
.leave-button:active:not(:disabled) {
  transform: scale(0.98);
}
.student-classes {
  display: grid;
  grid-template-columns: minmax(17rem, 0.9fr) minmax(0, 1.45fr);
  gap: 1.5rem;
  align-items: start;
  min-width: 0;
  padding: 0;
  border: 0;
  background: transparent;
  font-family: system-ui, sans-serif;
}

.student-classes *,
.student-classes *::before,
.student-classes *::after {
  box-sizing: border-box;
}

.join-card {
  min-width: 0;
  padding: 1.25rem;
  border: 1px solid var(--border-color);
  border-radius: 1.1rem;
  background: var(--surface-color);
}

.join-card-heading {
  display: flex;
  align-items: flex-start;
  gap: 0.85rem;
  margin-bottom: 1.5rem;
}

.join-card-heading > div {
  min-width: 0;
}

.join-card h2 {
  font-size: 1.35rem;
}

.join-description {
  margin: 0.45rem 0 0;
  color: var(--text-secondary);
  font-size: 0.85rem;
  line-height: 1.6;
}

.join-icon {
  display: grid;
  place-items: center;
  width: 3.75rem;
  height: 3.75rem;
  flex: 0 0 3.75rem;
  border-radius: 1rem;
  background: var(--nav-hover);
  color: var(--accent-color);
}

.join-icon svg {
  display: block;
  width: 34px;
  height: 34px;
  flex-shrink: 0;
}

.join-form .form-row {
  flex-direction: column;
}

.join-form input {
  flex: none;
  min-height: 3.25rem;
}

.join-form button {
  width: 100%;
}

.join-note {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  margin-top: 1.25rem;
  padding: 0.85rem;
  border-radius: 0.8rem;
  background: var(--nav-hover);
}

.join-note p {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.8rem;
  line-height: 1.6;
}

.info-icon {
  display: grid;
  place-items: center;
  width: 1.25rem;
  height: 1.25rem;
  flex-shrink: 0;
  border: 2px solid var(--accent-color);
  border-radius: 50%;
  color: var(--accent-color);
  font-size: 0.75rem;
  font-weight: 800;
}

.joined-panel {
  min-width: 0;
}

.joined-heading {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.joined-heading h2 {
  font-size: 1.4rem;
}

.class-count {
  padding: 0.35rem 0.65rem;
  border-radius: 99px;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-size: 0.8rem;
  font-weight: 800;
}

.joined-panel .class-list {
  margin-top: 0;
}

.class-list ul {
  gap: 1rem;
}

.class-list .class-card {
  min-width: 0;
  padding: 0;
  border-radius: 1rem;
  background: var(--surface-color);
}

.class-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 1rem 1.25rem;
  border-radius: 1rem 1rem 0 0;
  background: var(--nav-hover);
}

.class-books {
  display: block;
  width: 80px;
  height: 60px;
  flex: 0 0 80px;
}

.joined-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.4rem 0.7rem;
  border-radius: 99px;
  background: #e6f8df;
  color: #15803d;
  font-size: 0.8rem;
  font-weight: 800;
}

.class-card .class-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.25rem;
}

.teacher-avatar {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 3rem;
  flex: 0 0 3rem;
  border-radius: 50%;
  background: var(--nav-hover);
  color: var(--text-primary);
  font-size: 1.1rem;
  font-weight: 800;
}

.class-card .class-info {
  min-width: 0;
  padding-left: 1rem;
  border-left: 1px solid var(--border-color);
}

.class-card .class-info strong {
  font-size: 1.2rem;
}

.class-card-footer {
  display: flex;
  justify-content: flex-end;
  margin: 0 1.25rem;
  padding: 0.85rem 0;
  border-top: 1px solid var(--border-color);
}

.class-card .leave-confirmation {
  margin: 0 1.25rem;
  padding-bottom: 1rem;
}

.list-state {
  padding: 1.25rem;
  border: 1px dashed var(--border-color);
  border-radius: 1rem;
  background: var(--surface-color);
}

.empty-classes {
  text-align: center;
}

.empty-class-icon {
  color: var(--accent-color);
  font-size: 2rem;
}

.empty-classes h3 {
  color: var(--text-primary);
  font-size: 1.1rem;
}

@media (min-width: 1100px) {
  .student-classes {
    min-height: 0;
    grid-template-rows: minmax(0, 1fr);
    align-items: stretch;
  }

  .join-card {
    align-self: start;
    max-height: 100%;
    overflow-y: auto;
  }

  .joined-panel {
    display: flex;
    flex-direction: column;
    min-height: 0;
  }

  .joined-heading,
  .leave-error {
    flex-shrink: 0;
  }

  .joined-panel .class-list {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    padding: 0.25rem;
  }
}

@media (max-width: 900px) {
  .student-classes {
    grid-template-columns: minmax(0, 1fr);
  }
}

:global(.dark-theme) .joined-badge {
  background: #173b2a;
  color: #86efac;
}
</style>
