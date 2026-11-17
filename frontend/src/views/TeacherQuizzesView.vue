<script setup>
import { computed, nextTick, onMounted, ref } from "vue";
import { onBeforeRouteLeave, useRoute, useRouter } from "vue-router";
import { useStore } from "vuex";
import { confirmAction } from "../services/confirm_dialog";

const props = defineProps({
  reviewQuizId: { type: String, default: "" },
});

const isReviewPage = computed(() => Boolean(props.reviewQuizId));
const route = useRoute();
const router = useRouter();
const store = useStore();

const topics = ref([]);
const quizzes = ref([]);
const selectedTopicId = ref("");
const title = ref("");
const questionCount = ref(5);
const language = ref("banglish");
const selectedLearningMode = ref("personal_growth");

function learningModeLabel(mode) {
  const labels = {
    personal_growth: "Personal growth",
    exam_preparation: "Exam preparation",
  };

  return labels[mode] || "Mode unavailable";
}

const activeQuiz = ref(null);
const editTitle = ref("");
const editQuestions = ref([]);
const draftQuestionIndex = ref(0);
const originalEdit = ref("");

const page = ref(1);
const hasMore = ref(false);
const busy = ref("");
const errorMessage = ref("");
const successMessage = ref("");
const ready = ref(false);

const selectedSubject = ref("ict");
const selectedAcademicLevel = ref("hsc");

const subjectOptions = [{ value: "ict", label: "ICT" }];

const academicLevelOptions = [
  { value: "ssc", label: "SSC" },
  { value: "hsc", label: "HSC" },
];

const sscPracticeSlugs = new Set(
  [
    "ict-in-everyday-life",
    "e-learning",
    "e-governance-and-e-services",
    "e-commerce",
    "preventive-and-corrective-maintenance",
    "installing-and-uninstalling-software",
    "public-and-confidential-information",
    "cyber-risks-and-responsible-access",
    "internet-and-digital-content",
    "e-books-and-learning-resources",
    "word-processing",
    "save-and-save-as",
    "document-formatting-and-tables",
    "spreadsheets-and-cell-references",
    "multimedia-and-interactivity",
    "planning-a-presentation",
    "problem-solving-before-coding",
    "python-output-and-variables",
    "python-input-and-arithmetic",
    "python-decisions",
    "python-repetition-and-range",
    "bits-and-bytes-hsc-bridge",
    "binary-place-value-hsc-bridge",
    "first-html-page-optional-practice",
    "files-before-web-development",
  ].map((slug) => `ssc-ict-${slug}`),
);

const supportedTopics = computed(() =>
  topics.value.filter((topic) => {
    if (
      topic.subject !== selectedSubject.value ||
      topic.subject !== "ict" ||
      topic.academic_level !== selectedAcademicLevel.value
    ) {
      return false;
    }

    if (topic.academic_level === "ssc") {
      return sscPracticeSlugs.has(topic.slug);
    }

    return topic.academic_level === "hsc" && topic.slug === "number-systems";
  }),
);

function selectFirstSupportedTopic() {
  const currentTopicId = Number(selectedTopicId.value);

  if (!supportedTopics.value.some((topic) => topic.id === currentTopicId)) {
    selectedTopicId.value = supportedTopics.value[0]?.id ?? "";
  }
}

const isDraft = computed(() => activeQuiz.value?.status === "draft");

const hasUnsavedChanges = computed(
  () =>
    isDraft.value &&
    JSON.stringify({
      title: editTitle.value,
      questions: editQuestions.value,
    }) !== originalEdit.value,
);

function firstValidationMessage(value) {
  if (typeof value === "string") return value;

  if (value && typeof value === "object") {
    for (const child of Object.values(value)) {
      const message = firstValidationMessage(child);
      if (message) return message;
    }
  }

  return "";
}

async function api(path, options = {}) {
  const response = await fetch(`http://127.0.0.1:5000${path}`, {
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

  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error("Could not read the server response. Please try again.");
  }

  if (!response.ok) {
    throw new Error(
      firstValidationMessage(data.messages) ||
        data.error ||
        "Could not complete the request.",
    );
  }

  return data;
}

function jsonOptions(method, body) {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

async function runAction(name, action) {
  if (busy.value) return;

  busy.value = name;
  errorMessage.value = "";
  successMessage.value = "";

  try {
    await action();
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : "Something went wrong.";
  } finally {
    busy.value = "";
  }
}

async function canLeaveEditor() {
  if (!hasUnsavedChanges.value) return true;
  if (busy.value) return false;

  const quiz = activeQuiz.value;
  const token = store.state.auth.accessToken;

  busy.value = "confirmation";

  try {
    const accepted = await confirmAction({
      title: "Discard unsaved quiz edits?",
      message:
        "Your unsaved changes to the quiz title and questions will be lost.",
      confirmText: "Discard changes",
      cancelText: "Keep editing",
      variant: "warning",
    });

    return (
      accepted &&
      activeQuiz.value === quiz &&
      store.state.auth.accessToken === token
    );
  } finally {
    busy.value = "";
  }
}

function setActiveQuiz(quiz) {
  if (activeQuiz.value?.id !== quiz.id) draftQuestionIndex.value = 0;
  activeQuiz.value = quiz;
  editTitle.value = quiz.title;
  editQuestions.value = JSON.parse(JSON.stringify(quiz.questions));

  originalEdit.value = JSON.stringify({
    title: editTitle.value,
    questions: editQuestions.value,
  });
}

function updateSummary(quiz) {
  const { questions, ...summary } = quiz;

  quizzes.value = quizzes.value.map((item) =>
    item.id === quiz.id ? summary : item,
  );
}

async function fetchQuizList(nextPage) {
  const data = await api(`/api/teacher-quizzes?page=${nextPage}`);

  quizzes.value = data.quizzes;
  page.value = data.pagination.page;
  hasMore.value = data.pagination.has_more;
}

async function initialize() {
  await runAction("load", async () => {
    ready.value = false;

    if (isReviewPage.value) {
      const data = await api(
        `/api/teacher-quizzes/${encodeURIComponent(props.reviewQuizId)}`,
      );

      setActiveQuiz(data.quiz);
      ready.value = true;
      return;
    }

    const topicData = await api("/api/topics");
    topics.value = topicData.topics;

    selectFirstSupportedTopic();

    await fetchQuizList(1);

    if (route.query.assigned === "1") {
      successMessage.value =
        "Quiz assigned successfully. Student notifications saved.";
    }

    ready.value = true;
  });
}

async function generateQuiz() {
  if (busy.value) return;
  if (!(await canLeaveEditor())) return;

  await runAction("generate", async () => {
    const count = Number(questionCount.value);
    const quizTitle = title.value.trim();

    if (quizTitle.length < 3 || quizTitle.length > 150) {
      throw new Error("Title must be between 3 and 150 characters.");
    }

    if (!Number.isInteger(count) || count < 1 || count > 20) {
      throw new Error("Choose between 1 and 20 questions.");
    }

    const topicId = Number(selectedTopicId.value);

    if (!supportedTopics.value.some((topic) => topic.id === topicId)) {
      throw new Error("Select a supported topic.");
    }

    const data = await api(
      "/api/teacher-quizzes",
      jsonOptions("POST", {
        topic_id: topicId,
        title: quizTitle,
        question_count: count,
        response_language: language.value,
        learning_mode: selectedLearningMode.value,
      }),
    );

    await router.push({
      name: "teacher-quiz-review",
      params: { quizId: data.quiz.id },
    });
  });
}

async function openQuiz(id) {
  if (busy.value) return;

  await router.push({
    name: "teacher-quiz-review",
    params: { quizId: id },
  });
}

onBeforeRouteLeave(async () => {
  if (!store.getters["auth/isAuthenticated"]) return true;

  return await canLeaveEditor();
});

async function submitDraft(event) {
  if (busy.value || !isDraft.value) return;

  const invalidField = event.currentTarget.querySelector(":invalid");
  if (invalidField) {
    const card = invalidField.closest("[data-draft-question-index]");
    if (card) {
      draftQuestionIndex.value = Number(card.dataset.draftQuestionIndex);
      await nextTick();
    }
    invalidField.reportValidity();
    return;
  }

  await saveDraft();
}

async function saveDraft() {
  await runAction("save", async () => {
    if (!isDraft.value) return;

    const data = await api(
      `/api/teacher-quizzes/${activeQuiz.value.id}`,
      jsonOptions("PUT", {
        title: editTitle.value,
        questions: editQuestions.value,
      }),
    );

    setActiveQuiz(data.quiz);
    updateSummary(data.quiz);
    successMessage.value = "Draft changes saved.";
  });
}

async function publishQuiz() {
  if (!isDraft.value || busy.value || hasUnsavedChanges.value) return;

  const quiz = activeQuiz.value;
  const token = store.state.auth.accessToken;

  await runAction("publish", async () => {
    const accepted = await confirmAction({
      title: "Publish this quiz?",
      message:
        "The quiz questions cannot be edited after publication. Please check the saved draft before continuing.",
      confirmText: "Publish quiz",
      cancelText: "Cancel",
      variant: "primary",
    });

    if (
      !accepted ||
      activeQuiz.value !== quiz ||
      store.state.auth.accessToken !== token ||
      !isDraft.value ||
      hasUnsavedChanges.value
    ) {
      return;
    }

    const data = await api(
      `/api/teacher-quizzes/${quiz.id}/publish`,
      jsonOptions("POST", {}),
    );

    setActiveQuiz(data.quiz);
    updateSummary(data.quiz);
    successMessage.value = "Quiz published successfully.";
  });
}

async function changePage(nextPage) {
  await runAction("list", () => fetchQuizList(nextPage));
}
async function removeQuiz(quiz) {
  if (busy.value) return;

  const quizId = quiz.id;
  const token = store.state.auth.accessToken;

  await runAction("remove", async () => {
    const accepted = await confirmAction({
      title: "Remove this quiz?",
      message:
        `Remove "${quiz.title}" from Your quizzes?\n\n` +
        "It will remain available in Quiz History.",
      confirmText: "Remove quiz",
      cancelText: "Cancel",
      variant: "danger",
    });

    if (!accepted || store.state.auth.accessToken !== token) return;

    await api(
      `/api/teacher-quizzes/${encodeURIComponent(quizId)}/remove`,
      jsonOptions("PATCH", {}),
    );

    quizzes.value = quizzes.value.filter((item) => item.id !== quizId);
    successMessage.value = "Quiz moved to history.";

    try {
      const nextPage =
        quizzes.value.length === 0 && page.value > 1
          ? page.value - 1
          : page.value;

      await fetchQuizList(nextPage);
    } catch (error) {
      errorMessage.value =
        error instanceof Error
          ? `Quiz moved to history, but the list could not refresh: ${error.message}`
          : "Quiz moved to history. Refresh the list to continue.";
    }
  });
}

const assignmentOpen = ref(false);
const assignmentClasses = ref([]);
const assignmentStudents = ref([]);
const assignmentClassId = ref("");
const assignmentAudience = ref("all");
const selectedStudentIds = ref([]);
const studentsReady = ref(false);
const assignmentSaved = ref(false);

const availableAt = ref("");
const deadlineAt = ref("");
const reviewAt = ref("");
const timeLimitMinutes = ref(30);
const maxAttempts = ref(1);

function localDateTime(date) {
  const pad = (value) => String(value).padStart(2, "0");

  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-` +
    `${pad(date.getDate())}T${pad(date.getHours())}:` +
    `${pad(date.getMinutes())}`
  );
}

async function openAssignmentForm() {
  if (activeQuiz.value?.status !== "published") return;

  await runAction("assignment-load", async () => {
    const data = await api("/api/classes");

    assignmentClasses.value = data.classes;
    assignmentClassId.value = "";
    assignmentStudents.value = [];
    selectedStudentIds.value = [];
    assignmentAudience.value = "all";
    studentsReady.value = false;
    assignmentSaved.value = false;
    timeLimitMinutes.value = 30;
    maxAttempts.value = 1;

    const start = new Date(Date.now() + 5 * 60 * 1000);
    const deadline = new Date(start.getTime() + 24 * 60 * 60 * 1000);

    availableAt.value = localDateTime(start);
    deadlineAt.value = localDateTime(deadline);
    reviewAt.value = localDateTime(deadline);
    assignmentOpen.value = true;
  });
}

async function loadAssignmentStudents() {
  assignmentStudents.value = [];
  selectedStudentIds.value = [];
  studentsReady.value = false;

  const classroomId = Number(assignmentClassId.value);
  if (!Number.isInteger(classroomId) || classroomId < 1) return;

  await runAction("assignment-students", async () => {
    const data = await api(`/api/classes/${classroomId}`);

    assignmentStudents.value = data.students;
    studentsReady.value = true;
  });
}

async function assignQuiz() {
  if (assignmentSaved.value) return;

  await runAction("assign", async () => {
    if (activeQuiz.value?.status !== "published") {
      throw new Error("Select a published quiz.");
    }

    const classroomId = Number(assignmentClassId.value);

    if (
      !assignmentClasses.value.some((classroom) => classroom.id === classroomId)
    ) {
      throw new Error("Select one of your classes.");
    }

    if (!studentsReady.value) {
      throw new Error("Load the class student list first.");
    }

    if (assignmentStudents.value.length === 0) {
      throw new Error("This class has no enrolled students.");
    }

    if (!["all", "selected"].includes(assignmentAudience.value)) {
      throw new Error("Choose all students or selected students.");
    }

    const studentIds = [...new Set(selectedStudentIds.value)];

    if (assignmentAudience.value === "selected") {
      if (studentIds.length === 0) {
        throw new Error("Select at least one student.");
      }

      if (studentIds.length > 500) {
        throw new Error("Select no more than 500 students.");
      }

      if (
        !studentIds.every((id) =>
          assignmentStudents.value.some((student) => student.id === id),
        )
      ) {
        throw new Error("Selected students must belong to this class.");
      }
    }

    const start = new Date(availableAt.value);
    const deadline = new Date(deadlineAt.value);
    const review = new Date(reviewAt.value);

    if (
      !availableAt.value ||
      !deadlineAt.value ||
      !reviewAt.value ||
      [start, deadline, review].some((date) => Number.isNaN(date.getTime()))
    ) {
      throw new Error("Enter valid availability, deadline and review times.");
    }

    if (deadline <= start) {
      throw new Error("Deadline must be after the available time.");
    }

    if (deadline.getTime() <= Date.now()) {
      throw new Error("Deadline must be in the future.");
    }

    if (review < deadline) {
      throw new Error("Review time must be at or after the deadline.");
    }

    const minutes = Number(timeLimitMinutes.value);
    const attempts = Number(maxAttempts.value);

    if (!Number.isInteger(minutes) || minutes < 1 || minutes > 180) {
      throw new Error("Time limit must be between 1 and 180 minutes.");
    }

    if (!Number.isInteger(attempts) || attempts < 1 || attempts > 5) {
      throw new Error("Allowed attempts must be between 1 and 5.");
    }

    const data = await api(
      "/api/quiz-assignments",
      jsonOptions("POST", {
        quiz_id: activeQuiz.value.id,
        classroom_id: classroomId,
        audience: assignmentAudience.value,
        student_ids: assignmentAudience.value === "selected" ? studentIds : [],
        available_at: start.toISOString(),
        deadline_at: deadline.toISOString(),
        review_at: review.toISOString(),
        time_limit_minutes: minutes,
        max_attempts: attempts,
      }),
    );

    assignmentSaved.value = true;
    successMessage.value =
      `Quiz assigned to ${data.assignment.recipient_count} students. ` +
      "Notifications saved.";

    await router.push({
      name: "teacher-quizzes",
      query: { assigned: "1" },
    });
  });
}

onMounted(async () => {
  await initialize();
});
</script>

<template>
  <section
    class="quiz-page"
    :class="{
      'quiz-generator-page': !isReviewPage,
      'quiz-review-page': isReviewPage,
      'published-review-page':
        isReviewPage && activeQuiz?.status === 'published',
    }"
    :aria-busy="Boolean(busy)"
  >
    <header :class="isReviewPage ? 'review-hero' : 'generator-hero'">
      <div>
        <p class="eyebrow">TEACHER QUIZZES</p>
        <h1>
          {{ isReviewPage ? "Review and assign quiz" : "Generate quizzes" }}
        </h1>

        <p class="description">
          {{
            isReviewPage
              ? "Questions check koro, draft edit/save koro, tarpor publish ar assign koro."
              : "Choose a topic, generate a draft, and review it before publishing."
          }}
        </p>
      </div>

      <svg
        class="generator-art"
        width="220"
        height="168"
        viewBox="0 0 220 168"
        fill="none"
        aria-hidden="true"
      >
        <ellipse
          cx="111"
          cy="149"
          rx="79"
          ry="10"
          fill="#06349b"
          opacity=".35"
        />
        <path
          d="M30 30c2-11 4-13 13-15-9-2-11-4-13-14-2 10-4 12-13 14 9 2 11 4 13 15Z"
          fill="#ffdb55"
        />
        <g transform="rotate(10 108 84)">
          <rect x="50" y="23" width="111" height="128" rx="18" fill="#103ca5" />
          <rect
            x="49"
            y="18"
            width="111"
            height="128"
            rx="18"
            fill="#488af7"
            stroke="#86bcff"
            stroke-width="2"
          />
          <rect x="59" y="29" width="91" height="106" rx="12" fill="#f5f7ff" />
          <path d="M84 18h10a11 11 0 0 1 22 0h10v17H84z" fill="#ffc82e" />
          <circle cx="105" cy="16" r="4" fill="#205bd5" />
          <rect x="68" y="46" width="19" height="19" rx="5" fill="#1661e4" />
          <rect x="68" y="74" width="19" height="19" rx="5" fill="#1661e4" />
          <rect x="68" y="102" width="19" height="19" rx="5" fill="#1661e4" />
          <path
            d="m72 55 4 4 7-8m-11 32 4 4 7-8m-11 32 4 4 7-8"
            stroke="#ffdb55"
            stroke-width="3"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
          <path
            d="M95 51h40m-40 9h25m-25 19h40m-40 9h25m-25 19h40m-40 9h25"
            stroke="#a3b4e4"
            stroke-width="4"
            stroke-linecap="round"
          />
        </g>
        <g transform="rotate(32 175 84)">
          <path d="M165 44h20v81l-10 17-10-17V44Z" fill="#ffd34e" />
          <path d="M180 45h5v80l-10 17 5-17V45Z" fill="#eaa42c" />
          <path d="M165 122h20l-10 20-10-20Z" fill="#ffe8b9" />
          <path d="m171 134 4 8 4-8h-8Z" fill="#18346b" />
          <path d="M165 42a10 10 0 1 1 20 0v8h-20v-8Z" fill="#fb819b" />
          <path d="M165 49h20v6h-20z" fill="#f4f6ff" />
        </g>
      </svg>

      <div v-if="!isReviewPage" class="quiz-header-actions">
        <RouterLink
          :to="{ name: 'teacher-assigned-quizzes' }"
          class="assigned-quizzes-link"
        >
          Assigned Quizzes
        </RouterLink>

        <RouterLink
          :to="{ name: 'teacher-quiz-history' }"
          class="assigned-quizzes-link"
        >
          Quiz History
        </RouterLink>
      </div>
    </header>

    <p v-if="errorMessage" class="error" role="alert">
      {{ errorMessage }}
    </p>

    <p v-if="successMessage" class="success" role="status">
      {{ successMessage }}
    </p>

    <p v-if="busy" class="description" role="status">
      {{
        busy === "generate"
          ? "Generating your quiz. This may take a little time..."
          : "Please wait..."
      }}
    </p>

    <button
      v-if="!ready"
      type="button"
      :disabled="Boolean(busy)"
      @click="initialize"
    >
      Retry loading
    </button>

    <template v-if="ready">
      <div v-if="!isReviewPage" class="generator-workspace">
        <section
          class="panel generator-draft"
          aria-labelledby="generate-draft-heading"
        >
          <div class="generator-panel-heading">
            <span class="generator-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24">
                <path d="m13 2-8 12h6l-1 8 9-12h-6l1-8Z" />
              </svg>
            </span>
            <h2 id="generate-draft-heading">Generate a draft</h2>
          </div>

          <p class="description">
            Select a subject and level to see available quiz topics.
          </p>

          <p
            v-if="supportedTopics.length === 0"
            class="description"
            role="status"
          >
            Quiz generation is not available for this subject and level yet.
          </p>

          <form @submit.prevent="generateQuiz">
            <fieldset :disabled="Boolean(busy)" class="form-grid">
              <label>
                Subject
                <select
                  v-model="selectedSubject"
                  @change="selectFirstSupportedTopic"
                >
                  <option
                    v-for="subject in subjectOptions"
                    :key="subject.value"
                    :value="subject.value"
                  >
                    {{ subject.label }}
                  </option>
                </select>
              </label>

              <label>
                Academic level
                <select
                  v-model="selectedAcademicLevel"
                  @change="selectFirstSupportedTopic"
                >
                  <option
                    v-for="level in academicLevelOptions"
                    :key="level.value"
                    :value="level.value"
                  >
                    {{ level.label }}
                  </option>
                </select>
              </label>

              <label class="wide">
                Quiz title
                <input
                  v-model="title"
                  required
                  minlength="3"
                  maxlength="150"
                  placeholder="ICT Practice Quiz"
                />
              </label>

              <label>
                Topic
                <select v-model="selectedTopicId" required>
                  <option disabled value="">Select a topic</option>

                  <option
                    v-for="topic in supportedTopics"
                    :key="topic.id"
                    :value="topic.id"
                  >
                    {{ topic.title }}
                  </option>
                </select>
              </label>

              <label>
                Questions
                <input
                  v-model.number="questionCount"
                  type="number"
                  min="1"
                  max="20"
                  step="1"
                  required
                />
              </label>

              <label>
                Language
                <select v-model="language">
                  <option value="banglish">Banglish</option>
                  <option value="english">English</option>
                </select>
              </label>

              <label>
                Learning mode
                <select v-model="selectedLearningMode">
                  <option value="personal_growth">Personal growth</option>
                  <option value="exam_preparation">Exam preparation</option>
                </select>
              </label>

              <p class="description wide">
                Supports selected SSC ICT lessons and HSC Number Systems. Review
                every generated question before publishing. Full board-format
                practice is not available yet.
              </p>

              <button
                class="primary wide"
                type="submit"
                :disabled="supportedTopics.length === 0"
              >
                {{ busy === "generate" ? "Generating..." : "Generate draft " }}
              </button>
            </fieldset>
          </form>
        </section>

        <section
          class="panel generator-library"
          aria-labelledby="quiz-list-heading"
        >
          <div class="heading-row">
            <div class="generator-panel-heading">
              <span class="generator-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                  <path d="M6 3h8l4 4v14H6zM14 3v5h4M9 12h6m-6 4h6" />
                </svg>
              </span>
              <h2 id="quiz-list-heading">Quiz</h2>
            </div>

            <button
              type="button"
              :disabled="Boolean(busy)"
              @click="changePage(page)"
            >
              Refresh
            </button>
          </div>

          <p v-if="quizzes.length === 0" class="description">
            No quizzes on this page.
          </p>

          <div class="quiz-list">
            <article
              v-for="quiz in quizzes"
              :key="quiz.id"
              class="quiz-list-row"
            >
              <button
                type="button"
                class="quiz-item"
                :class="{ selected: activeQuiz?.id === quiz.id }"
                :disabled="Boolean(busy)"
                @click="openQuiz(quiz.id)"
              >
                <strong>{{ quiz.title }}</strong>
                <span class="generator-meta">
                  <span
                    class="generator-status"
                    :class="{ 'is-published': quiz.status === 'published' }"
                  >
                    {{ quiz.status }}
                  </span>
                  <span>{{ quiz.question_count }} questions</span>
                  <span>{{ quiz.response_language }}</span>
                  <span>{{ learningModeLabel(quiz.learning_mode) }}</span>
                </span>
              </button>

              <button
                type="button"
                class="remove-quiz"
                :disabled="Boolean(busy)"
                :aria-label="`Remove ${quiz.title} from the quiz list`"
                @click="removeQuiz(quiz)"
              >
                Remove
              </button>
            </article>
          </div>

          <div class="heading-row pagination">
            <button
              type="button"
              :disabled="Boolean(busy) || page <= 1"
              @click="changePage(page - 1)"
            >
              Previous
            </button>

            <span>Page {{ page }}</span>

            <button
              type="button"
              :disabled="Boolean(busy) || !hasMore"
              @click="changePage(page + 1)"
            >
              Next
            </button>
          </div>
        </section>
      </div>

      <section v-if="isReviewPage && activeQuiz" class="panel review-panel">
        <section
          v-if="activeQuiz.status === 'published' && assignmentOpen"
          class="assignment-workspace"
        >
          <div class="assignment-heading">
            <div>
              <div class="assignment-heading-title">
                <h2>Assign quiz</h2>
                <span class="published-badge">Published</span>
              </div>
              <p>{{ activeQuiz.title }}</p>
            </div>
            <button
              type="button"
              :disabled="Boolean(busy)"
              @click="assignmentOpen = false"
            >
              ← Back to review
            </button>
          </div>

          <p v-if="assignmentClasses.length === 0" class="description">
            Create a class from your teacher dashboard first.
          </p>

          <form v-else @submit.prevent="assignQuiz">
            <fieldset
              class="form-grid assignment-grid"
              :disabled="Boolean(busy) || assignmentSaved"
            >
              <label class="assignment-half">
                Class
                <select
                  v-model="assignmentClassId"
                  required
                  @change="loadAssignmentStudents"
                >
                  <option disabled value="">Select a class</option>

                  <option
                    v-for="classroom in assignmentClasses"
                    :key="classroom.id"
                    :value="classroom.id"
                  >
                    {{ classroom.name }}
                  </option>
                </select>
              </label>

              <button
                v-if="assignmentClassId && !studentsReady"
                type="button"
                class="wide"
                @click="loadAssignmentStudents"
              >
                Retry loading students
              </button>

              <p
                v-if="studentsReady"
                class="description wide assignment-enrolled"
              >
                {{ assignmentStudents.length }} enrolled students.
              </p>

              <label class="assignment-half">
                Assign to
                <select v-model="assignmentAudience">
                  <option value="all">All enrolled students</option>
                  <option value="selected">Selected students</option>
                </select>
              </label>

              <div
                v-if="assignmentAudience === 'selected' && studentsReady"
                class="student-picker wide"
              >
                <p class="description">
                  Selected: {{ selectedStudentIds.length }}
                </p>

                <label
                  v-for="student in assignmentStudents"
                  :key="student.id"
                  class="student-choice"
                >
                  <input
                    v-model="selectedStudentIds"
                    type="checkbox"
                    :value="student.id"
                  />
                  <span>{{ student.name }} — {{ student.email }}</span>
                </label>
              </div>

              <label>
                Available from
                <input v-model="availableAt" type="datetime-local" required />
              </label>

              <label>
                Deadline
                <input v-model="deadlineAt" type="datetime-local" required />
              </label>

              <label>
                Review available from
                <input v-model="reviewAt" type="datetime-local" required />
              </label>

              <label class="assignment-half">
                Time limit (minutes)
                <input
                  v-model.number="timeLimitMinutes"
                  type="number"
                  min="1"
                  max="180"
                  step="1"
                  required
                />
              </label>

              <label class="assignment-half">
                Allowed attempts
                <input
                  v-model.number="maxAttempts"
                  type="number"
                  min="1"
                  max="5"
                  step="1"
                  required
                />
              </label>

              <div class="assignment-footer wide">
                <p class="description">Times use your device timezone.</p>
                <button
                  type="submit"
                  class="primary"
                  :disabled="!studentsReady || assignmentStudents.length === 0"
                >
                  {{
                    assignmentSaved
                      ? "Assignment saved"
                      : busy === "assign"
                        ? "Assigning..."
                        : "Assign to students"
                  }}
                </button>
              </div>
            </fieldset>
          </form>
        </section>

        <template v-else-if="activeQuiz.status === 'published'">
          <div class="review-summary">
            <h2>{{ activeQuiz.title }}</h2>
            <span class="published-badge">Published</span>
            <span>{{ learningModeLabel(activeQuiz.learning_mode) }}</span>
            <span class="review-read-only">Read-only</span>
            <button
              type="button"
              class="primary review-assign"
              :disabled="Boolean(busy)"
              @click="openAssignmentForm"
            >
              {{
                assignmentSaved ? "Create another assignment" : "Assign quiz"
              }}
            </button>
          </div>

          <section
            v-if="editQuestions[draftQuestionIndex]"
            class="published-question-workspace"
          >
            <article
              v-for="question in editQuestions.slice(
                draftQuestionIndex,
                draftQuestionIndex + 1,
              )"
              :key="question.id"
              class="published-question-grid"
            >
              <div class="published-question-main">
                <div class="review-question-heading">
                  <div>
                    <p class="eyebrow">Question {{ draftQuestionIndex + 1 }}</p>
                    <h3>{{ question.question_text }}</h3>
                  </div>
                </div>

                <ul class="review-options">
                  <li
                    v-for="option in ['a', 'b', 'c', 'd']"
                    :key="option"
                    class="review-option"
                    :class="{
                      'correct-option':
                        question.correct_option === option.toUpperCase(),
                    }"
                  >
                    <strong class="review-letter">{{
                      option.toUpperCase()
                    }}</strong>
                    <span>{{ question[`option_${option}`] }}</span>
                    <strong
                      v-if="question.correct_option === option.toUpperCase()"
                      class="correct-label"
                    >
                      Correct
                    </strong>
                  </li>
                </ul>
              </div>

              <aside class="published-answer">
                <h3>Correct answer</h3>
                <p v-if="question.correct_option" class="published-answer-key">
                  <strong>{{ question.correct_option }}</strong>
                  <span>{{
                    question[`option_${question.correct_option.toLowerCase()}`]
                  }}</span>
                </p>
                <p v-else>No answer recorded.</p>
                <h3>Explanation</h3>
                <p>{{ question.explanation || "No explanation provided." }}</p>
              </aside>
            </article>

            <nav
              class="published-navigation"
              aria-label="Published quiz questions"
            >
              <button
                type="button"
                :disabled="draftQuestionIndex === 0"
                @click="draftQuestionIndex--"
              >
                ‹ Previous
              </button>
              <button
                type="button"
                :disabled="draftQuestionIndex >= editQuestions.length - 1"
                @click="draftQuestionIndex++"
              >
                Next ›
              </button>
              <span class="draft-position" aria-live="polite">
                Question {{ draftQuestionIndex + 1 }} of
                {{ editQuestions.length }}
              </span>
            </nav>
          </section>
          <p v-else class="description">
            No questions were returned for this published quiz.
          </p>
        </template>

        <template v-else>
          <form novalidate @submit.prevent="submitDraft">
            <fieldset
              :disabled="Boolean(busy) || !isDraft"
              class="editor draft-editor"
            >
              <div class="draft-title-row">
                <label class="draft-title">
                  <span>Quiz title</span>
                  <input
                    v-model="editTitle"
                    required
                    minlength="3"
                    maxlength="150"
                  />
                </label>
                <div class="draft-meta">
                  <span class="badge draft-status">{{
                    isDraft ? "Draft" : activeQuiz.status
                  }}</span>
                  <span class="badge">{{
                    learningModeLabel(activeQuiz.learning_mode)
                  }}</span>
                </div>
              </div>

              <article
                v-for="(question, index) in editQuestions"
                v-show="draftQuestionIndex === index"
                :key="question.id"
                :data-draft-question-index="index"
                class="draft-question"
              >
                <div class="draft-question-main">
                  <label>
                    Question text
                    <textarea
                      v-model="question.question_text"
                      required
                      maxlength="1000"
                      rows="2"
                    ></textarea>
                  </label>

                  <div class="options-grid">
                    <label v-for="option in ['a', 'b', 'c', 'd']" :key="option">
                      Option {{ option.toUpperCase() }}
                      <textarea
                        v-model="question[`option_${option}`]"
                        :class="{
                          'draft-correct-option':
                            question.correct_option === option.toUpperCase(),
                        }"
                        rows="3"
                        required
                        maxlength="255"
                      ></textarea>
                    </label>
                  </div>
                </div>

                <div class="draft-answer-row">
                  <label>
                    Correct answer
                    <select v-model="question.correct_option" required>
                      <option
                        v-for="option in ['A', 'B', 'C', 'D']"
                        :key="option"
                        :value="option"
                      >
                        {{ option }}
                      </option>
                    </select>
                  </label>

                  <label>
                    Explanation
                    <textarea
                      v-model="question.explanation"
                      required
                      maxlength="2000"
                      rows="3"
                    ></textarea>
                  </label>
                </div>
              </article>
              <p v-if="!editQuestions.length" class="draft-position">
                No questions in this draft.
              </p>

              <div class="draft-actions">
                <button
                  type="button"
                  :disabled="draftQuestionIndex === 0"
                  @click="draftQuestionIndex--"
                >
                  ‹ Previous
                </button>
                <button
                  type="button"
                  :disabled="draftQuestionIndex >= editQuestions.length - 1"
                  @click="draftQuestionIndex++"
                >
                  Next ›
                </button>
                <span
                  v-if="editQuestions.length"
                  class="draft-position"
                  aria-live="polite"
                >
                  Question {{ draftQuestionIndex + 1 }} of
                  {{ editQuestions.length }}
                </span>

                <template v-if="isDraft">
                  <span
                    v-if="hasUnsavedChanges"
                    class="draft-position draft-unsaved"
                    >Save edits before publishing.</span
                  >
                  <button
                    type="submit"
                    class="draft-save"
                    :disabled="!editQuestions.length"
                  >
                    {{ busy === "save" ? "Saving..." : "Save draft" }}
                  </button>
                  <button
                    type="button"
                    class="primary"
                    :disabled="
                      Boolean(busy) ||
                      hasUnsavedChanges ||
                      !editQuestions.length
                    "
                    @click="publishQuiz"
                  >
                    {{ busy === "publish" ? "Publishing..." : "Publish quiz" }}
                  </button>
                </template>
              </div>
            </fieldset>
          </form>
        </template>
      </section>

      <section v-if="!isReviewPage && selectedResults" class="panel">
        <TeacherQuizMistakeReport
          :key="selectedResults.assignment.id"
          :assignment-id="selectedResults.assignment.id"
        />
      </section>
    </template>
  </section>
</template>

<style scoped>
.quiz-page {
  display: grid;
  gap: 1.5rem;
  min-width: 0;
  color: var(--text-primary);
}

.eyebrow {
  color: var(--accent-color);
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

h1,
h2,
h3 {
  margin: 0;
  overflow-wrap: anywhere;
}

h1 {
  font-size: clamp(1.6rem, 4vw, 2.4rem);
}

h2 {
  font-size: 1.2rem;
}

h3 {
  font-size: 1rem;
}

.description {
  color: var(--text-secondary);
  line-height: 1.7;
}

.panel {
  min-width: 0;
  padding: 1.5rem;
  background: var(--surface-color);
  border: 1px solid var(--border-color);
  border-radius: 1rem;
}

fieldset {
  min-width: 0;
  border: 0;
  padding: 0;
  margin: 1rem 0 0;
}

.form-grid,
.options-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.wide {
  grid-column: 1 / -1;
}

label,
.editor,
.question-card {
  display: grid;
  gap: 0.65rem;
}

label {
  min-width: 0;
  font-weight: 600;
  font-size: 0.9rem;
}

input,
select,
textarea,
button {
  font: inherit;
  box-sizing: border-box;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
}

input,
select,
textarea {
  width: 100%;
  min-width: 0;
  padding: 0.8rem;
  color: var(--text-primary);
  background: var(--page-background);
}

textarea {
  resize: vertical;
}

button {
  padding: 0.75rem 1rem;
  background: var(--page-background);
  color: var(--accent-color);
  font-weight: 700;
  cursor: pointer;
  transition:
    transform 0.2s ease,
    background-color 0.2s ease;
}

button:hover:not(:disabled) {
  background: var(--nav-hover);
  transform: translateY(-2px);
}

button:active:not(:disabled) {
  transform: scale(0.98);
}

.primary {
  background: var(--accent-color);
  color: #fff;
}

.primary:hover:not(:disabled) {
  background: var(--accent-hover);
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

input:focus-visible,
select:focus-visible,
textarea:focus-visible,
button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.heading-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.quiz-list {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
}

.quiz-item {
  display: grid;
  gap: 0.4rem;
  text-align: left;
  overflow-wrap: anywhere;
}

.quiz-item span {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.selected {
  border-color: var(--accent-color);
}

.pagination {
  margin-top: 1rem;
}

.question-card {
  padding: 1rem;
  gap: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--page-background);
}

.editor {
  gap: 1.25rem;
}

.badge {
  padding: 0.4rem 0.7rem;
  border-radius: 0.5rem;
  color: var(--accent-color);
  background: var(--nav-hover);
  font-size: 0.85rem;
}

.publish {
  margin-top: 1rem;
}

.error {
  color: #dc2626;
  line-height: 1.6;
}

.success {
  color: var(--accent-color);
  line-height: 1.6;
}

.assignment-section {
  display: grid;
  gap: 1rem;
  margin-top: 1.5rem;
}

.student-picker {
  display: grid;
  gap: 0.75rem;
  max-height: 300px;
  overflow-y: auto;
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
}

.student-choice {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.student-choice input {
  width: 1.1rem;
  height: 1.1rem;
  flex-shrink: 0;
  accent-color: var(--accent-color);
}

.student-choice span {
  overflow-wrap: anywhere;
}

.best-score {
  margin: 0;
  color: var(--accent-color);
  font-weight: 700;
}

summary {
  cursor: pointer;
  color: var(--accent-color);
  font-weight: 600;
  padding: 0.5rem 0;
}

summary:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.attempt-results {
  display: grid;
  gap: 0.75rem;
  margin-top: 0.75rem;
}

.attempt-result {
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  overflow-wrap: anywhere;
}

.submission-review {
  display: grid;
  gap: 1rem;
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-color);
  min-width: 0;
}

.review-question {
  display: grid;
  gap: 0.9rem;
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--surface-color);
  min-width: 0;
}

.review-question h4 {
  margin: 0;
  line-height: 1.6;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.review-options {
  display: grid;
  gap: 0.6rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.review-options li {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.8rem;
  border: 1px solid var(--border-color);
  border-radius: 0.6rem;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.review-options .answer-correct {
  border-color: #16a34a;
  background: rgb(22 163 74 / 10%);
}

.review-options .answer-wrong {
  border-color: #dc2626;
  background: rgb(220 38 38 / 10%);
}

.answer-label {
  padding: 0.2rem 0.5rem;
  border-radius: 0.4rem;
  background: var(--nav-hover);
  color: var(--text-primary);
  font-size: 0.75rem;
  font-weight: 700;
}

.review-explanation {
  margin: 0;
  color: var(--text-secondary);
  line-height: 1.7;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}

.review-feedback {
  display: grid;
  gap: 1rem;
  padding: 1rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--surface-color);
  min-width: 0;
}

.review-feedback h4 {
  margin: 0;
  overflow-wrap: anywhere;
}

.review-feedback p {
  margin: 0;
}

.review-feedback button {
  justify-self: start;
}

@media (max-width: 540px) {
  .panel {
    padding: 1rem;
  }

  .form-grid,
  .options-grid {
    grid-template-columns: 1fr;
  }
}

@media (prefers-reduced-motion: reduce) {
  button {
    transition: none;
  }
}
.assigned-quizzes-link {
  display: inline-block;
  margin-top: 0.75rem;
  color: var(--accent-color);
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 4px;
}

.assigned-quizzes-link:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 4px;
}
.quiz-list-row {
  display: flex;
  align-items: stretch;
  gap: 0.75rem;
  min-width: 0;
}

.quiz-list-row .quiz-item {
  flex: 1;
  min-width: 0;
}

.remove-quiz {
  flex-shrink: 0;
  align-self: center;
  color: #dc2626;
}
.remove-quiz:hover:not(:disabled) {
  background: #fee2e2;
}

@media (max-width: 540px) {
  .quiz-list-row {
    flex-direction: column;
  }

  .remove-quiz {
    align-self: flex-start;
  }
}
.quiz-header-actions {
  display: flex;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 1rem;
}

.quiz-page button,
.quiz-page .assigned-quizzes-link {
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.quiz-page button:not(.quiz-item):not(.remove-quiz),
.quiz-page .assigned-quizzes-link {
  border: 1px solid #2450db;
  background: #2450db;
  color: #fff;
}

.quiz-page .assigned-quizzes-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-top: 0;
  padding: 0.75rem 1rem;
  border-radius: 0.65rem;
  font: inherit;
  font-weight: 700;
  text-decoration: none;
}

.quiz-page button:not(.quiz-item):not(.remove-quiz):hover:not(:disabled),
.quiz-page .assigned-quizzes-link:hover {
  border-color: #1d3fb8;
  background: #1d3fb8;
  color: #fff;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.quiz-page button.quiz-item {
  background: var(--page-background);
  color: #2450db;
}

.quiz-page button.quiz-item:hover:not(:disabled) {
  border-color: #2450db;
  background: var(--nav-hover);
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.quiz-page button.remove-quiz {
  border-color: #dc2626;
  background: transparent;
  color: #dc2626;
}

.quiz-page button.remove-quiz:hover:not(:disabled) {
  border-color: #dc2626;
  background: rgb(220 38 38 / 10%);
  color: #dc2626;
  box-shadow: 0 0.6rem 1rem rgb(220 38 38 / 20%);
  transform: translateY(-2px);
}

.quiz-page button:active:not(:disabled),
.quiz-page .assigned-quizzes-link:active {
  transform: scale(0.98);
}

.quiz-page .assigned-quizzes-link:focus-visible {
  outline: 2px solid #2450db;
  outline-offset: 3px;
}

.quiz-page button.remove-quiz:focus-visible {
  outline-color: #dc2626;
}

.quiz-generator-page {
  width: 100%;
  max-width: 100rem;
  margin-inline: auto;
  gap: 0.9rem;
  align-content: start;
}

.generator-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(7rem, 16%) auto;
  align-items: center;
  gap: clamp(0.65rem, 1.6vw, 1.6rem);
  min-width: 0;
  padding: clamp(1rem, 2vw, 1.7rem);
  border: 1px solid #1769ed;
  border-radius: 1.15rem;
  background:
    radial-gradient(
      ellipse at 75% 110%,
      rgb(71 221 255 / 46%),
      transparent 54%
    ),
    linear-gradient(112deg, #123ac5, #0968e5 56%, #069dec);
}

.generator-hero .eyebrow {
  margin: 0 0 0.45rem;
  color: #ffda4a;
}

.generator-hero h1 {
  color: #fff;
  font-size: clamp(2rem, 4.4vw, 4.2rem);
  line-height: 1.05;
}

.generator-hero .description {
  margin: 0.55rem 0 0;
  color: #f2f7ff;
  line-height: 1.5;
}

.generator-art {
  display: block;
  width: 100%;
  height: clamp(6.5rem, 16dvh, 10rem);
}

.generator-hero .quiz-header-actions {
  justify-content: flex-end;
  margin: 0;
}

.quiz-generator-page .generator-hero .assigned-quizzes-link {
  padding: 0.6rem 0.85rem;
  border-color: transparent;
  background: #f7faff;
  color: #163b9d;
  font-size: 0.88rem;
  white-space: nowrap;
}

.quiz-generator-page .generator-hero .assigned-quizzes-link:hover {
  background: #e3edff;
  color: #122d7e;
}

.generator-workspace {
  display: grid;
  grid-template-columns: minmax(0, 1.8fr) minmax(0, 1fr);
  gap: 0.9rem;
  min-width: 0;
  min-height: 0;
}

.generator-workspace > .panel {
  padding: clamp(0.85rem, 1.4vw, 1.4rem);
  box-shadow: 0 0.18rem 0.7rem rgb(25 65 155 / 7%);
}

.generator-panel-heading {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.generator-icon {
  display: grid;
  width: 2.3rem;
  height: 2.3rem;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 0.65rem;
  background: var(--nav-hover);
  color: var(--accent-color);
}

.generator-icon svg {
  width: 1.25rem;
  height: 1.25rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.7;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.generator-draft > .description {
  margin: 0.5rem 0 0;
}

.generator-draft .form-grid {
  gap: 0.85rem 1rem;
  margin-top: 0.9rem;
}

.generator-draft .form-grid label {
  gap: 0.4rem;
}

.generator-draft :is(input, select) {
  min-height: 2.75rem;
  padding: 0.5rem 0.7rem;
}

.generator-draft .form-grid .description {
  margin: 0;
  font-size: 0.8rem;
  line-height: 1.45;
}

.generator-draft .form-grid .primary {
  padding-block: 0.65rem;
}

.generator-library {
  display: flex;
  min-height: 0;
  flex-direction: column;
}

.generator-library .heading-row {
  gap: 0.4rem;
}

.quiz-generator-page .generator-library button {
  padding: 0.4rem 0.55rem;
  font-size: 0.8rem;
}

.generator-library .quiz-list {
  align-content: start;
  gap: 0.35rem;
  min-height: 0;
  margin-top: 0.6rem;
}

.generator-library .quiz-list-row {
  align-items: center;
  gap: 0.35rem;
  padding: 0.3rem 0.45rem;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  background: var(--page-background);
}

.quiz-generator-page .generator-library .quiz-item {
  gap: 0.1rem;
  border-color: transparent;
  padding: 0.15rem;
  line-height: 1.2;
  background: transparent;
  color: var(--accent-color);
}

.quiz-generator-page .generator-library .quiz-item.selected {
  border-color: var(--accent-color);
  background: var(--nav-hover);
}

.generator-library .quiz-item .generator-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.1rem 0.28rem;
  color: var(--text-secondary);
  font-size: 0.66rem;
  line-height: 1.2;
}

.generator-library .quiz-item .generator-meta > span {
  font-size: inherit;
}

.generator-library .generator-status {
  display: inline-block;
  padding: 0.05rem 0.25rem;
  border-radius: 0.3rem;
  background: var(--nav-hover);
  color: var(--accent-color);
  font-size: inherit;
  text-transform: capitalize;
}

.generator-library .generator-status.is-published {
  background: #d7f3df;
  color: #166534;
}

.generator-library .pagination {
  flex-shrink: 0;
  margin-top: auto;
  padding-top: 0.75rem;
}

.quiz-generator-page .generator-hero,
.quiz-generator-page .quiz-list-row {
  transition:
    transform 0.4s ease-in-out,
    box-shadow 0.4s ease-in-out;
}

.quiz-generator-page .generator-hero:hover,
.quiz-generator-page .quiz-list-row:hover {
  transform: translateY(-6px);
  box-shadow: 0 0.55rem 1.15rem rgb(30 64 175 / 13%);
}

.quiz-generator-page .generator-library .quiz-list-row button {
  transition:
    background-color 0.18s ease,
    box-shadow 0.18s ease,
    transform 0.18s ease;
}

.quiz-generator-page
  .generator-library
  .quiz-list-row
  button:hover:not(:disabled) {
  transform: translateX(3px);
}

.quiz-generator-page
  .generator-library
  .quiz-list-row
  button:active:not(:disabled) {
  transform: scale(0.98);
}

.quiz-generator-page > :is(.error, .success, .description) {
  margin: 0;
}

@media (min-width: 1100px) and (min-height: 680px) {
  :global(.has-sidebar:has(.quiz-generator-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    padding: 1rem clamp(1rem, 1.7vw, 1.5rem);
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.quiz-generator-page) .app-topbar) {
    flex-shrink: 0;
    margin-bottom: 0.65rem;
  }

  :global(.has-sidebar:has(.quiz-generator-page) .page-transition-wrapper) {
    display: flex;
    flex: 1;
    min-height: 0;
  }

  .quiz-generator-page {
    display: flex;
    flex-direction: column;
    min-height: 0;
  }

  .generator-hero {
    flex-shrink: 0;
  }

  .generator-workspace {
    flex: 1 1 auto;
  }

  .generator-workspace > .panel {
    min-height: 0;
  }

  .generator-draft,
  .generator-library .quiz-list {
    overflow: auto;
    overscroll-behavior-y: contain;
  }

  .generator-library .quiz-list {
    padding: 0.4rem 0.3rem 0.2rem;
  }
}

@media (min-width: 1100px) and (max-height: 850px) {
  .generator-hero {
    padding-block: 0.65rem;
  }

  .generator-art {
    height: 6.5rem;
  }

  .generator-draft .form-grid {
    gap: 0.55rem 0.85rem;
    margin-top: 0.65rem;
  }

  .generator-draft :is(input, select) {
    min-height: 2.35rem;
    padding-block: 0.38rem;
  }

  .generator-draft .form-grid .primary {
    padding-block: 0.5rem;
  }

  .generator-library .quiz-list {
    gap: 0.25rem;
  }

  .generator-library .quiz-list-row {
    padding-block: 0.16rem;
  }
}

@media (max-width: 1000px) {
  .generator-workspace {
    grid-template-columns: minmax(0, 1fr);
  }

  .generator-hero {
    grid-template-columns: minmax(0, 1fr) minmax(6rem, 24%);
  }

  .generator-hero .quiz-header-actions {
    grid-column: 1 / -1;
    justify-content: flex-start;
  }
}

@media (max-width: 540px) {
  .generator-hero {
    grid-template-columns: minmax(0, 1fr);
  }

  .generator-art {
    display: none;
  }

  .generator-library .quiz-list-row {
    flex-direction: row;
  }
}
.generator-hero h1 {
  color: #ffda4a;
  font-size: clamp(2rem, 4.4vw, 4.2rem);
  line-height: 1.05;
}
.quiz-review-page {
  width: 100%;
  max-width: 100rem;
  margin-inline: auto;
  gap: 0.8rem;
}

.review-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(6rem, 10rem);
  align-items: center;
  gap: 1rem;
  padding: 0.9rem clamp(1rem, 3vw, 2rem);
  border-radius: 1.15rem;
  background: linear-gradient(112deg, #1437ad, #0967e6 60%, #0b83dd);
}

.review-hero .eyebrow,
.review-hero .description {
  margin: 0;
  color: #fff;
}

.review-hero h1 {
  margin: 0.2rem 0 0.3rem;
  color: #ffda4a;
  font-size: clamp(1.7rem, 3vw, 2.7rem);
  line-height: 1.12;
}

.review-hero .generator-art {
  display: block;
  width: 100%;
  height: 6rem;
}

.review-panel {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding: 1rem;
}

.review-summary {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
  color: var(--text-secondary);
}

.review-summary h2 {
  color: var(--text-primary);
  font-size: clamp(1.25rem, 2vw, 1.7rem);
}

.published-badge,
.correct-label {
  padding: 0.25rem 0.6rem;
  border-radius: 999px;
  background: #d8f4e3;
  color: #14532d;
  font-size: 0.78rem;
  font-weight: 700;
}

.review-read-only {
  margin-inline-start: auto;
}

.review-questions {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  border: 1px solid var(--border-color);
  border-radius: 0.85rem;
  background: var(--page-background);
}

.review-questions > h2 {
  padding: 0.6rem 0.85rem;
  background: var(--nav-hover);
}

.review-question-list {
  display: grid;
  align-content: start;
  gap: 0.65rem;
  min-height: 0;
  padding: 0.65rem;
}

.review-question-list:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: -2px;
}

.review-question {
  display: grid;
  gap: 0.65rem;
  min-width: 0;
  padding: 0.85rem;
  border: 1px solid var(--border-color);
  border-radius: 0.8rem;
  background: var(--surface-color);
  overflow-wrap: anywhere;
}

.review-question-heading {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.review-question-heading .eyebrow {
  margin: 0 0 0.2rem;
  text-transform: uppercase;
}

.review-question-heading h3 {
  font-size: 1.1rem;
  white-space: pre-wrap;
}

.review-number,
.review-letter {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  font-weight: 800;
}

.review-number {
  width: 2.4rem;
  height: 2.4rem;
  border-radius: 0.6rem;
  background: #2450db;
  color: #fff;
}

.review-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.review-option {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.4rem 0.65rem;
  min-width: 0;
  padding: 0.55rem 0.65rem;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  background: var(--page-background);
}

.review-option > span {
  flex: 1 1 8rem;
  min-width: 0;
  white-space: pre-wrap;
}

.review-letter {
  width: 1.8rem;
  height: 1.8rem;
  border-radius: 50%;
  background: var(--nav-hover);
  color: var(--accent-color);
}

.correct-option {
  border-color: #34a369;
  background: color-mix(in srgb, var(--surface-color) 87%, #34a369);
}

.review-explanation {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 0.6rem;
  margin: 0;
  padding: 0.55rem 0.65rem;
  border-radius: 0.55rem;
  background: var(--nav-hover);
  white-space: pre-wrap;
}

.review-panel > .assignment-section {
  margin-top: 0;
}

.review-panel > .assignment-section > button {
  justify-self: start;
}

/* Keep natural content height and let the published card fill spare desktop space. */
.published-review-page .review-panel {
  min-width: 0;
}
.published-review-page .review-summary {
  padding-bottom: 0.75rem;
  border-bottom: 1px solid var(--border-color);
}
.published-review-page .review-read-only {
  margin-inline-start: 0;
}
.review-assign {
  margin-inline-start: auto;
}

.published-question-workspace {
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  gap: 0.8rem;
  min-width: 0;
}

.published-question-grid {
  display: grid;
  flex: 1 1 auto;
  grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);
  gap: 1rem;
}

.published-question-main {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  min-width: 0;
}

.published-question-main .review-options {
  flex: 1 1 auto;
  grid-auto-rows: minmax(min-content, 1fr);
}
.published-question-main .review-option {
  align-content: center;
}

.published-answer {
  min-width: 0;
  padding: 0.85rem;
  border-radius: 0.8rem;
  background: var(--nav-hover);
}
.published-answer p {
  margin: 0.4rem 0 0.8rem;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.published-answer-key {
  display: flex;
  gap: 0.5rem;
  padding: 0.6rem;
  border: 1px solid #34a369;
  border-radius: 0.55rem;
}
.published-answer-key span {
  min-width: 0;
}

.published-navigation {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.55rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border-color);
}
.published-navigation button {
  padding: 0.5rem 0.8rem;
}

@media (min-width: 1100px) and (min-height: 680px) {
  :global(.app-content:has(.published-review-page)) {
    display: flex;
    flex-direction: column;
    height: auto;
    min-height: 100dvh;
    box-sizing: border-box;
  }
  :global(.app-content:has(.published-review-page) .app-topbar) {
    flex: 0 0 auto;
  }
  :global(.page-transition-wrapper:has(.published-review-page)) {
    display: flex;
    flex: 1 0 auto;
  }
  .published-review-page {
    display: flex;
    flex-direction: column;
  }
  .published-review-page > .review-panel {
    flex: 1 0 auto;
  }
}

@media (max-width: 760px) {
  .published-question-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .review-assign {
    margin-inline-start: 0;
  }
}

@media (max-width: 640px) {
  .review-hero,
  .review-options {
    grid-template-columns: minmax(0, 1fr);
  }

  .review-hero .generator-art {
    display: none;
  }

  .review-read-only {
    margin-inline-start: 0;
  }
}

.draft-editor {
  margin: 0;
  gap: 0.9rem;
}

.draft-title-row,
.draft-title,
.draft-meta,
.draft-actions {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.draft-title {
  flex: 1;
}
.draft-title span {
  white-space: nowrap;
}
.draft-meta {
  flex-wrap: wrap;
}
.draft-meta .draft-status {
  color: #754b00;
  background: #ffebb4;
}

.draft-question {
  display: grid;
  grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);
  gap: 1rem;
}

.draft-question-main,
.draft-answer-row {
  display: grid;
  align-content: start;
  gap: 0.65rem;
  min-width: 0;
}

.draft-answer-row {
  border-inline-start: 1px solid var(--border-color);
  padding-inline-start: 1rem;
}

.draft-editor label {
  gap: 0.3rem;
}
.draft-editor input,
.draft-editor select,
.draft-editor textarea {
  padding: 0.5rem 0.65rem;
}
.draft-question .options-grid {
  gap: 0.55rem 0.75rem;
}
.draft-editor .draft-correct-option {
  border-color: #16996d;
  background: color-mix(in srgb, #16a36f 11%, var(--page-background));
}

.draft-actions {
  flex-wrap: wrap;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border-color);
}

.draft-actions button {
  padding: 0.5rem 0.8rem;
}
.draft-position {
  color: var(--text-secondary);
  font-size: 0.85rem;
}
.draft-save {
  margin-inline-start: auto;
}

@media (max-width: 760px) {
  .draft-title-row {
    align-items: stretch;
    flex-direction: column;
  }
  .draft-question {
    grid-template-columns: minmax(0, 1fr);
  }
  .draft-answer-row {
    border-inline-start: 0;
    padding-inline-start: 0;
  }
  .draft-save {
    margin-inline-start: 0;
  }
}

.assignment-workspace {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  min-width: 0;
}

.assignment-heading,
.assignment-heading-title,
.assignment-footer {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.assignment-heading,
.assignment-footer {
  justify-content: space-between;
}

.assignment-heading {
  padding-bottom: 0.65rem;
  border-bottom: 1px solid var(--border-color);
}

.assignment-heading h2 {
  font-size: 1.4rem;
}
.assignment-heading p,
.assignment-footer p,
.assignment-enrolled {
  margin: 0;
  color: var(--text-secondary);
}
.assignment-heading p {
  margin-top: 0.15rem;
}

.assignment-workspace form {
  flex: 1 1 auto;
}
.assignment-workspace .assignment-grid {
  height: 100%;
  box-sizing: border-box;
  margin: 0;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  align-content: start;
  grid-template-rows: repeat(3, auto) 1fr;
  gap: 0.65rem 0.85rem;
}

.assignment-grid > label {
  grid-column: span 2;
  gap: 0.3rem;
}
.assignment-grid > .assignment-half {
  grid-column: span 3;
}
.assignment-grid > label > :is(input, select) {
  padding: 0.5rem 0.65rem;
}
.assignment-grid > .assignment-enrolled {
  order: 1;
}
.assignment-grid > .student-picker {
  max-height: 7.5rem;
}
.assignment-grid > .assignment-footer {
  order: 2;
  align-self: end;
  padding-top: 0.65rem;
  border-top: 1px solid var(--border-color);
}

@media (max-width: 760px) {
  .assignment-workspace .assignment-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .assignment-grid > label,
  .assignment-grid > .assignment-half {
    grid-column: 1 / -1;
  }
}
</style>
