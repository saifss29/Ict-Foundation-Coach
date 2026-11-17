<script setup>
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { useStore } from "vuex";

const router = useRouter();
const store = useStore();
const API_BASE = "http://127.0.0.1:5000";

const currentUser = computed(() => store.state.auth.currentUser);
const academicLevel = computed(() => currentUser.value?.academic_level);

const hasAcademicLevel = computed(() =>
  ["ssc", "hsc"].includes(academicLevel.value),
);

const studyLevelLabel = computed(() =>
  hasAcademicLevel.value ? academicLevel.value.toUpperCase() : "",
);

const selectedAcademicLevel = ref("");
const isSavingLevel = ref(false);
const levelError = ref("");

const topics = ref([]);
const isTopicsLoading = ref(true);
const isLoading = ref(false);
const errorMessage = ref("");

const conversations = ref([]);
const isHistoryLoading = ref(false);
const isConversationLoading = ref(false);
const historyError = ref("");
const historyPage = ref(0);
const historyHasNext = ref(false);

const savedResponseLanguage = localStorage.getItem(
  "ict-coach-response-language",
);

const responseLanguage = ref(
  ["banglish", "english"].includes(savedResponseLanguage)
    ? savedResponseLanguage
    : "banglish",
);

const selectedTopic = computed({
  get: () => store.state.tutor.selectedTopic,
  set: (value) => store.commit("tutor/SET_SELECTED_TOPIC", value),
});

const message = computed({
  get: () => store.state.tutor.draftMessage,
  set: (value) => store.commit("tutor/SET_DRAFT_MESSAGE", value),
});

const sessionId = computed({
  get: () => store.state.tutor.sessionId,
  set: (value) => store.commit("tutor/SET_SESSION_ID", value),
});

const messages = computed(() => store.state.tutor.messages);

const learningMode = computed({
  get: () => store.state.tutor.learningMode,
  set: (value) => store.commit("tutor/SET_LEARNING_MODE", value),
});

const selectedTopicData = computed(() =>
  topics.value.find((topic) => topic.title === selectedTopic.value),
);

const subjectTopics = computed(() =>
  topics.value.filter(
    (topic) =>
      topic.subject === "ict" &&
      topic.academic_level === academicLevel.value &&
      topic.slug === `${academicLevel.value}-ict`,
  ),
);

// Quiz selection is separate from the tutor conversation.
const quizSearch = ref("");
const quizTopics = ref([]);
const quizPage = ref(0);
const quizHasMore = ref(false);
const isQuizSearchLoading = ref(false);
const isGeneratingQuiz = ref(false);
const quizError = ref("");
const selectedQuizTopic = ref(null);
const quizLanguage = ref(responseLanguage.value);
const quizMode = ref("personal_growth");

let loadedQuizSearch = "";

function getLearningModeLabel(mode) {
  return mode === "exam_preparation" ? "Exam Preparation" : "Personal Growth";
}

function setLearningMode(mode) {
  if (
    isLoading.value ||
    !["exam_preparation", "personal_growth"].includes(mode) ||
    learningMode.value === mode
  ) {
    return;
  }

  learningMode.value = mode;
  startNewChat();
}

function getWelcomeMessage(language, topicTitle = "") {
  if (!topicTitle) {
    return language === "banglish"
      ? "Hi! Age ekta learning topic select koro, tarpor tomar ICT question koro."
      : "Hi! Select a learning topic first, then ask your ICT question.";
  }

  return language === "banglish"
    ? `"${topicTitle}" topic select kora hoise. Ekhon ei topic niye tomar question koro.`
    : `"${topicTitle}" is selected. You can now ask a question about this topic.`;
}

function setWelcomeMessage() {
  store.commit("tutor/SET_MESSAGES", [
    {
      id: "welcome",
      role: "assistant",
      text: getWelcomeMessage(responseLanguage.value, selectedTopic.value),
    },
  ]);
}

function initializeConversation() {
  const userId = currentUser.value?.id ?? null;

  if (store.state.tutor.ownerId !== userId) {
    store.commit("tutor/RESET_STATE", userId);
  }

  if (messages.value.length === 0) {
    setWelcomeMessage();
  }
}

function startNewChat() {
  if (isLoading.value) {
    return;
  }

  sessionId.value = null;
  message.value = "";
  errorMessage.value = "";
  setWelcomeMessage();
}

function selectTopic(topicTitle) {
  if (isLoading.value || selectedTopic.value === topicTitle) {
    return;
  }

  selectedTopic.value = topicTitle;
  startNewChat();
}

function setResponseLanguage(language) {
  if (
    isLoading.value ||
    !["banglish", "english"].includes(language) ||
    responseLanguage.value === language
  ) {
    return;
  }

  responseLanguage.value = language;

  localStorage.setItem("ict-coach-response-language", language);

  startNewChat();
}

function escapeHtml(value) {
  const replacements = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;",
  };

  return String(value ?? "").replace(
    /[&<>"']/g,
    (character) => replacements[character],
  );
}

function formatAssistantText(text) {
  return escapeHtml(text)
    .split("\n")
    .map((line) => {
      if (/^\s*---+\s*$/.test(line)) {
        return "<hr>";
      }

      const inlineText = line
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/`([^`]+)`/g, "<code>$1</code>");

      const heading = inlineText.match(/^#{1,3}\s+(.+)$/);

      if (heading) {
        return `<h3>${heading[1]}</h3>`;
      }

      const listItem = inlineText.match(/^\s*[-*•]\s+(.+)$/);

      if (listItem) {
        return `<p class="markdown-list-item">• ${listItem[1]}</p>`;
      }

      if (!inlineText.trim()) {
        return '<div class="markdown-spacer"></div>';
      }

      return `<p>${inlineText}</p>`;
    })
    .join("");
}

function clearAuthAndRedirect() {
  store.commit("auth/CLEAR_AUTH");
  router.replace("/login");
}

function getErrorText(error, fallback) {
  return error instanceof Error ? error.message : fallback;
}

function isCurrentRequest(accessToken) {
  return store.state.auth.accessToken === accessToken;
}

async function apiRequest(path, accessToken, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
      Authorization: `Bearer ${accessToken}`,
    },
  });

  if (!isCurrentRequest(accessToken)) {
    return null;
  }

  if (response.status === 401) {
    clearAuthAndRedirect();
    return null;
  }

  const data = await response.json().catch(() => null);

  if (!isCurrentRequest(accessToken)) {
    return null;
  }

  if (!response.ok) {
    throw new Error(
      data?.error || data?.msg || "Request failed. Please try again.",
    );
  }

  if (!data || typeof data !== "object") {
    throw new Error("Server returned an invalid response.");
  }

  return data;
}

async function loadTopics() {
  const accessToken = store.state.auth.accessToken;

  if (!accessToken) {
    router.replace("/login");
    isTopicsLoading.value = false;
    return;
  }

  try {
    const data = await apiRequest("/api/topics", accessToken);

    if (!data) {
      return;
    }

    if (!Array.isArray(data.topics)) {
      throw new Error("Server returned invalid learning topics.");
    }

    topics.value = data.topics;

    const selectedStillAvailable = topics.value.some(
      (topic) => topic.title === selectedTopic.value,
    );

    const selectedIsSubject = subjectTopics.value.some(
      (topic) => topic.title === selectedTopic.value,
    );

    // Preserve saved legacy chats; use ICT for new chats.
    if (!selectedStillAvailable || (!sessionId.value && !selectedIsSubject)) {
      selectedTopic.value = subjectTopics.value[0]?.title || "";

      startNewChat();
    }
  } catch (error) {
    if (isCurrentRequest(accessToken)) {
      errorMessage.value = getErrorText(
        error,
        "Could not load learning topics.",
      );
    }
  } finally {
    isTopicsLoading.value = false;
  }
}

async function loadHistory(loadMore = false) {
  const accessToken = store.state.auth.accessToken;

  if (!accessToken || isHistoryLoading.value) {
    return;
  }

  if (loadMore && !historyHasNext.value) {
    return;
  }

  isHistoryLoading.value = true;
  historyError.value = "";

  const nextPage = loadMore ? historyPage.value + 1 : 1;

  try {
    const data = await apiRequest(
      `/api/chat/conversations?page=${nextPage}`,
      accessToken,
    );

    if (!data) {
      return;
    }

    if (!Array.isArray(data.conversations) || !data.pagination) {
      throw new Error("Server returned invalid history data.");
    }

    const combined = loadMore
      ? [...conversations.value, ...data.conversations]
      : data.conversations;

    conversations.value = [
      ...new Map(
        combined.map((conversation) => [conversation.id, conversation]),
      ).values(),
    ];

    historyPage.value = nextPage;
    historyHasNext.value = data.pagination.has_next;
  } catch (error) {
    if (isCurrentRequest(accessToken)) {
      historyError.value = getErrorText(error, "Could not load chat history.");
    }
  } finally {
    isHistoryLoading.value = false;
  }
}

async function openConversation(conversationId) {
  const accessToken = store.state.auth.accessToken;

  if (!accessToken || isLoading.value || isTopicsLoading.value) {
    return;
  }

  isLoading.value = true;
  isConversationLoading.value = true;
  historyError.value = "";

  try {
    let page = 1;
    let hasNext = true;
    let conversation = null;
    const loadedMessages = [];

    while (hasNext) {
      const data = await apiRequest(
        `/api/chat/conversations/${encodeURIComponent(conversationId)}?page=${page}`,
        accessToken,
      );

      if (!data) {
        return;
      }

      if (
        !data.conversation ||
        !Array.isArray(data.messages) ||
        !data.pagination
      ) {
        throw new Error("Server returned invalid conversation data.");
      }

      conversation = data.conversation;
      loadedMessages.push(...data.messages);

      hasNext = data.pagination.has_next;
      page += 1;
    }

    if (!conversation || !isCurrentRequest(accessToken)) {
      return;
    }

    if (!["banglish", "english"].includes(conversation.response_language)) {
      throw new Error("Conversation has an unsupported language.");
    }

    if (
      !["exam_preparation", "personal_growth"].includes(
        conversation.learning_mode,
      )
    ) {
      throw new Error("Conversation has an unsupported learning mode.");
    }

    const conversationTopic = topics.value.find(
      (topic) => topic.title === conversation.topic,
    );

    selectedTopic.value = conversation.topic;
    responseLanguage.value = conversation.response_language;
    learningMode.value = conversation.learning_mode;
    sessionId.value = conversation.id;
    message.value = "";
    errorMessage.value = "";

    localStorage.setItem(
      "ict-coach-response-language",
      conversation.response_language,
    );

    store.commit(
      "tutor/SET_MESSAGES",
      loadedMessages.map((chatMessage) => ({
        ...chatMessage,
        id: `saved-${chatMessage.id}`,
        topicTitle:
          chatMessage.role === "assistant" ? conversation.topic : undefined,
        topicSlug:
          chatMessage.role === "assistant"
            ? conversationTopic?.slug
            : undefined,
      })),
    );
  } catch (error) {
    if (isCurrentRequest(accessToken)) {
      historyError.value = getErrorText(
        error,
        "Could not open this conversation.",
      );
    }
  } finally {
    isConversationLoading.value = false;
    isLoading.value = false;
  }
}

function formatHistoryDate(value) {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "";
  }

  return date.toLocaleDateString([], {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

async function sendMessage() {
  const studentMessage = message.value.trim();
  const accessToken = store.state.auth.accessToken;
  const questionTopic = selectedTopicData.value;

  if (!accessToken) {
    router.replace("/login");
    return;
  }

  if (
    !studentMessage ||
    !questionTopic ||
    isLoading.value ||
    isTopicsLoading.value
  ) {
    return;
  }

  const questionTopicTitle = questionTopic.title;
  const questionTopicSlug = questionTopic.slug;
  const questionLanguage = responseLanguage.value;
  const questionLearningMode = learningMode.value;
  const requestSessionId = sessionId.value;
  const studentMessageId = `student-${crypto.randomUUID()}`;

  store.commit("tutor/ADD_MESSAGE", {
    id: studentMessageId,
    role: "student",
    text: studentMessage,
  });

  message.value = "";
  errorMessage.value = "";
  isLoading.value = true;

  try {
    const data = await apiRequest("/api/chat", accessToken, {
      method: "POST",
      body: JSON.stringify({
        message: studentMessage,
        topic: questionTopicTitle,
        topic_slug: questionTopicSlug,
        session_id: requestSessionId,
        response_language: questionLanguage,
        learning_mode: questionLearningMode,
      }),
    });

    if (!data) {
      return;
    }

    if (
      typeof data.answer !== "string" ||
      !data.answer.trim() ||
      typeof data.session_id !== "string"
    ) {
      throw new Error("Tutor returned an incomplete answer.");
    }

    sessionId.value = data.session_id;

    store.commit("tutor/ADD_MESSAGE", {
      id: `assistant-${crypto.randomUUID()}`,
      role: "assistant",
      text: data.answer,
      topicTitle: questionTopicTitle,
      topicSlug: questionTopicSlug,
    });

    await loadHistory();
  } catch (error) {
    if (isCurrentRequest(accessToken)) {
      store.commit(
        "tutor/SET_MESSAGES",
        messages.value.filter(
          (chatMessage) => chatMessage.id !== studentMessageId,
        ),
      );

      message.value = studentMessage;

      errorMessage.value = getErrorText(error, "Chat request failed.");
    }
  } finally {
    isLoading.value = false;
  }
}

async function loadLearningContent() {
  initializeConversation();
  await loadTopics();

  if (store.getters["auth/isAuthenticated"] && hasAcademicLevel.value) {
    await loadHistory();
  }
}

async function saveAcademicLevel() {
  if (isSavingLevel.value) {
    return;
  }

  levelError.value = "";

  if (!["ssc", "hsc"].includes(selectedAcademicLevel.value)) {
    levelError.value = "Select SSC or HSC.";
    return;
  }

  const accessToken = store.state.auth.accessToken;

  if (!accessToken) {
    await router.replace("/login");
    return;
  }

  isSavingLevel.value = true;

  try {
    const data = await apiRequest("/api/auth/me/academic-level", accessToken, {
      method: "PATCH",
      body: JSON.stringify({
        academic_level: selectedAcademicLevel.value,
      }),
    });

    if (!data) {
      return;
    }

    if (!data.user || !["ssc", "hsc"].includes(data.user.academic_level)) {
      throw new Error("Server returned an invalid study level.");
    }

    store.commit("auth/SET_AUTH", {
      token: accessToken,
      user: data.user,
    });

    store.commit("tutor/RESET_STATE", data.user.id);

    await loadLearningContent();
  } catch (error) {
    if (isCurrentRequest(accessToken)) {
      levelError.value = getErrorText(error, "Could not save study level.");
    }
  } finally {
    isSavingLevel.value = false;
  }
}

onMounted(async () => {
  const accessToken = store.state.auth.accessToken;

  if (!accessToken) {
    await router.replace("/login");
    return;
  }

  try {
    const data = await apiRequest("/api/auth/me", accessToken);

    if (!data) {
      return;
    }

    if (!data.user || data.user.role !== "student") {
      throw new Error("Could not load your student profile.");
    }

    store.commit("auth/SET_AUTH", {
      token: accessToken,
      user: data.user,
    });

    if (hasAcademicLevel.value) {
      await loadLearningContent();
    }
  } catch (error) {
    if (isCurrentRequest(accessToken)) {
      levelError.value = getErrorText(
        error,
        "Could not load your profile. Refresh the page to try again.",
      );
    }
  }
});
const tutorMessageList = ref(null);
const tutorHistoryExpanded = ref(false);

const tutorMessages = computed(() =>
  messages.value.filter((item) => item.id !== "welcome"),
);

const hasTutorConversation = computed(
  () => Boolean(sessionId.value) || tutorMessages.value.length > 0,
);

const tutorHistory = computed(() =>
  tutorHistoryExpanded.value
    ? conversations.value
    : conversations.value.slice(0, 3),
);

watch(
  () => [messages.value.length, isLoading.value, isConversationLoading.value],
  async () => {
    await nextTick();

    const container = tutorMessageList.value;
    if (!container) return;

    const items = container.querySelectorAll(".message");
    const latest = items[items.length - 1];

    if (latest?.dataset.role === "assistant") {
      // Long answer-er shuru dekhabe.
      container.scrollTop +=
        latest.getBoundingClientRect().top -
        container.getBoundingClientRect().top -
        12;
    } else {
      container.scrollTop = container.scrollHeight;
    }
  },
  { flush: "post" },
);
</script>

<template>
  <section class="home-page">
    <section
      v-if="!hasAcademicLevel"
      class="study-level-card"
      aria-labelledby="study-level-heading"
    >
      <p class="eyebrow">YOUR LEARNING PATH</p>
      <h2 id="study-level-heading">Select your study level</h2>

      <p>
        Tomar learning topics dekhte SSC ba HSC select koro. Save korar por ei
        selection change kora jabe na.
      </p>

      <form @submit.prevent="saveAcademicLevel">
        <label for="student-study-level"> Study level </label>

        <select
          id="student-study-level"
          v-model="selectedAcademicLevel"
          :disabled="isSavingLevel"
          required
        >
          <option value="" disabled>Select your study level</option>
          <option value="ssc">SSC</option>
          <option value="hsc">HSC</option>
        </select>

        <p v-if="levelError" class="error-message" role="alert">
          {{ levelError }}
        </p>

        <button type="submit" class="history-action" :disabled="isSavingLevel">
          {{ isSavingLevel ? "Saving..." : "Save and continue" }}
        </button>
      </form>
    </section>

    <p v-if="hasAcademicLevel && levelError" class="error-message" role="alert">
      {{ levelError }}
    </p>

    <div v-if="hasAcademicLevel" class="learning-layout tutor-workspace">
      <section class="subject-toolbar" aria-label="Tutor settings">
        <div class="subject-control">
          <label for="tutor-subject" class="eyebrow">YOUR SUBJECT</label>

          <select
            id="tutor-subject"
            :value="selectedTopic"
            :disabled="isLoading || isTopicsLoading || !subjectTopics.length"
            @change="selectTopic($event.target.value)"
          >
            <option v-if="!selectedTopic" value="">
              {{ isTopicsLoading ? "Loading subjects..." : "Select subject" }}
            </option>

            <option
              v-if="
                selectedTopic &&
                !subjectTopics.some((topic) => topic.title === selectedTopic)
              "
              :value="selectedTopic"
            >
              {{ selectedTopic }}
            </option>

            <option
              v-for="subject in subjectTopics"
              :key="subject.id"
              :value="subject.title"
            >
              {{ studyLevelLabel }} · ICT
            </option>
          </select>

          <small v-if="!isTopicsLoading && !subjectTopics.length">
            No subject available yet.
          </small>
        </div>

        <div class="toolbar-actions">
          <div class="tutor-switch" aria-label="Response language">
            <button
              v-for="language in ['banglish', 'english']"
              :key="language"
              type="button"
              :class="{ active: responseLanguage === language }"
              :aria-pressed="responseLanguage === language"
              :disabled="isLoading"
              @click="setResponseLanguage(language)"
            >
              {{ language === "banglish" ? "Banglish" : "English" }}
            </button>
          </div>

          <button
            v-if="hasTutorConversation"
            type="button"
            class="tutor-outline"
            :aria-expanded="tutorHistoryExpanded"
            :disabled="isLoading"
            @click="tutorHistoryExpanded = !tutorHistoryExpanded"
          >
            {{ tutorHistoryExpanded ? "Close history" : "Previous chats" }}
          </button>

          <button
            type="button"
            class="tutor-outline"
            :disabled="isLoading"
            @click="
              tutorHistoryExpanded = false;
              startNewChat();
            "
          >
            ＋ New Chat
          </button>
        </div>
      </section>

      <section
        class="tutor-stage"
        :class="{ 'welcome-state': !hasTutorConversation }"
        :aria-busy="isLoading"
        aria-label="Tutor conversation"
      >
        <header class="tutor-stage-heading">
          <h1>Tutor</h1>
          <p v-if="hasTutorConversation">Ask Maira</p>
        </header>

        <div
          v-if="!hasTutorConversation && !isConversationLoading"
          class="tutor-welcome"
        >
          <div class="tutor-orb" aria-hidden="true"></div>

          <p class="maira-welcome-label">Ask Maira</p>

          <h2>Your learning space</h2>
          <p>Ask Maira a question and understand any topic.</p>

          <small class="tutor-topic-status">
            <span class="status-dot" aria-hidden="true"></span>
            {{
              selectedTopicData
                ? `Talking about ${selectedTopicData.title}`
                : isTopicsLoading
                  ? "Subjects loading..."
                  : "Select a subject to start learning"
            }}
          </small>
        </div>

        <div
          v-else
          ref="tutorMessageList"
          class="tutor-messages"
          role="log"
          aria-label="Your questions and Maira's answers"
          aria-live="polite"
          tabindex="0"
        >
          <article
            v-for="chatMessage in tutorMessages"
            :key="chatMessage.id"
            class="message"
            :class="chatMessage.role"
            :data-role="chatMessage.role"
          >
            <span class="message-label">
              {{ chatMessage.role === "assistant" ? "MAIRA" : "YOU" }}
            </span>

            <div
              v-if="chatMessage.role === 'assistant'"
              class="message-content"
              v-html="formatAssistantText(chatMessage.text)"
            ></div>

            <p v-else class="student-message-text">
              {{ chatMessage.text }}
            </p>
          </article>

          <p v-if="isLoading" class="loading-message" role="status">
            {{
              isConversationLoading
                ? "Previous conversation loading..."
                : "Maira is preparing your answer..."
            }}
          </p>

          <p v-else-if="!tutorMessages.length" class="history-empty">
            Send a question to continue this conversation.
          </p>
        </div>
      </section>

      <section
        v-if="!hasTutorConversation || tutorHistoryExpanded"
        class="tutor-history"
        aria-labelledby="tutor-history-heading"
      >
        <div class="tutor-history-heading">
          <h2 id="tutor-history-heading">Previous conversations</h2>

          <div class="tutor-history-actions">
            <button
              v-if="!tutorHistoryExpanded && conversations.length > 3"
              type="button"
              class="tutor-text-button"
              @click="tutorHistoryExpanded = true"
            >
              View all
            </button>

            <button
              v-if="historyHasNext"
              type="button"
              class="tutor-text-button"
              :disabled="isHistoryLoading || isLoading"
              @click="
                tutorHistoryExpanded = true;
                loadHistory(true);
              "
            >
              {{ isHistoryLoading ? "Loading..." : "Load more" }}
            </button>

            <button
              v-if="tutorHistoryExpanded && !hasTutorConversation"
              type="button"
              class="tutor-text-button"
              @click="tutorHistoryExpanded = false"
            >
              Show less
            </button>
          </div>
        </div>

        <p v-if="isHistoryLoading" class="loading-message" role="status">
          Loading history...
        </p>

        <p
          v-else-if="!conversations.length && !historyError"
          class="history-empty"
        >
          No saved conversations yet. Ask your first question to get started.
        </p>

        <div
          v-if="conversations.length"
          class="tutor-history-grid"
          tabindex="0"
          aria-label="Saved conversations"
        >
          <button
            v-for="conversation in tutorHistory"
            :key="conversation.id"
            type="button"
            class="history-item"
            :class="{ active: sessionId === conversation.id }"
            :aria-pressed="sessionId === conversation.id"
            :disabled="isLoading || isTopicsLoading"
            @click="
              tutorHistoryExpanded = false;
              openConversation(conversation.id);
            "
          >
            <strong>{{ conversation.title }}</strong>

            <span>
              {{ conversation.topic }} ·
              {{
                conversation.response_language === "banglish"
                  ? "Banglish"
                  : "English"
              }}
            </span>

            <span>
              {{ getLearningModeLabel(conversation.learning_mode) }}
            </span>

            <small>
              {{ formatHistoryDate(conversation.updated_at) }}
            </small>
          </button>
        </div>
      </section>

      <form class="tutor-composer" @submit.prevent="sendMessage">
        <label for="message">Your question</label>

        <textarea
          id="message"
          v-model="message"
          rows="2"
          maxlength="1000"
          :disabled="isLoading"
          :placeholder="
            responseLanguage === 'banglish'
              ? 'Example: Binary number system ki?'
              : 'Example: What is the binary number system?'
          "
        ></textarea>

        <div class="tutor-composer-footer">
          <div class="tutor-mode-settings">
            <div class="tutor-mode-row">
              <span class="eyebrow">LEARNING MODE</span>

              <div class="tutor-switch" aria-label="Learning mode">
                <button
                  v-for="mode in ['personal_growth', 'exam_preparation']"
                  :key="mode"
                  type="button"
                  :class="{ active: learningMode === mode }"
                  :aria-pressed="learningMode === mode"
                  :disabled="isLoading"
                  @click="setLearningMode(mode)"
                >
                  {{ getLearningModeLabel(mode) }}
                </button>
              </div>
            </div>

            <small>Changing mode starts a new chat.</small>
          </div>

          <button
            type="submit"
            class="tutor-ask-button"
            :disabled="
              isTopicsLoading ||
              isLoading ||
              !selectedTopicData ||
              !message.trim()
            "
          >
            {{
              isConversationLoading
                ? "Loading..."
                : isLoading
                  ? "Thinking..."
                  : "Ask"
            }}
            <span aria-hidden="true">→</span>
          </button>
        </div>

        <p v-if="errorMessage" class="error-message" role="alert">
          {{ errorMessage }}
        </p>

        <p v-if="historyError" class="error-message" role="alert">
          {{ historyError }}
          <button
            type="button"
            class="tutor-text-button"
            :disabled="isHistoryLoading || isLoading"
            @click="loadHistory()"
          >
            Retry history
          </button>
        </p>
      </form>
    </div>
  </section>
</template>

<style scoped>
.home-page {
  display: grid;
  gap: 1.3rem;
  min-width: 0;
}

.eyebrow,
.hero-label {
  margin: 0;
  color: var(--accent-color);
  font-size: 0.68rem;
  font-weight: 900;
  letter-spacing: 0.09em;
}

.welcome-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1.5rem;
  overflow: hidden;
  border: 1px solid #efd263;
  border-radius: 1.25rem;
  padding: 1.75rem;
  background:
    radial-gradient(
      circle at 72% 0%,
      rgb(255 255 255 / 65%),
      transparent 18rem
    ),
    linear-gradient(120deg, #fff5c9, #fee58e 55%, #eaf1ff);
}

.hero-content {
  min-width: 0;
}

.hero-label {
  color: #8a5a00;
}

.welcome-card h1 {
  margin: 0.7rem 0 0.85rem;
  color: #172554;
  font-size: clamp(1.85rem, 3.6vw, 3rem);
  line-height: 1.1;
}

.welcome-card h1 span {
  color: #1d4ed8;
}

.welcome-card p:not(.hero-label) {
  max-width: 570px;
  margin: 0;
  color: #475569;
  line-height: 1.65;
}

.hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
  margin-top: 1.1rem;
}

.hero-meta span {
  border-radius: 99rem;
  padding: 0.43rem 0.65rem;
  background: rgb(255 255 255 / 58%);
  color: #475569;
  font-size: 0.75rem;
  font-weight: 800;
}

.hero-meta span:first-child {
  color: #15803d;
}

.hero-visual {
  position: relative;
  width: 13rem;
  height: 11rem;
  flex: 0 0 auto;
}

.hero-code,
.hero-book {
  position: absolute;
  display: grid;
  place-items: center;
  box-shadow: 0 1rem 2rem rgb(30 64 175 / 20%);
}

.hero-code {
  top: 1rem;
  left: 0.5rem;
  z-index: 2;
  width: 7.5rem;
  height: 7.5rem;
  border-radius: 2rem;
  background: #1d4ed8;
  color: #facc15;
  font-size: 2rem;
  font-weight: 900;
  transform: rotate(7deg);
}

.hero-book {
  right: 0.25rem;
  bottom: 0.3rem;
  z-index: 3;
  width: 4.1rem;
  height: 3rem;
  border-radius: 0.9rem;
  background: #fff;
  color: #1d4ed8;
  font-size: 0.82rem;
  font-weight: 950;
  transform: rotate(-8deg);
}

.hero-orb {
  position: absolute;
  border-radius: 50%;
}

.orb-one {
  top: 0.2rem;
  right: 0.8rem;
  width: 3rem;
  height: 3rem;
  background: rgb(249 115 22 / 82%);
}

.orb-two {
  bottom: 0.3rem;
  left: 1rem;
  width: 1.2rem;
  height: 1.2rem;
  background: #22c55e;
}

.hero-spark {
  position: absolute;
  z-index: 4;
  color: #fff;
  font-size: 1.35rem;
}

.spark-one {
  top: 0.2rem;
  left: 3.8rem;
}

.spark-two {
  right: 1.4rem;
  bottom: 3.4rem;
  color: #1d4ed8;
}

.learning-layout {
  display: grid;
  grid-template-columns:
    minmax(300px, 0.78fr)
    minmax(520px, 1.38fr)
    minmax(230px, 0.56fr);
  align-items: start;
  gap: 1.15rem;
}

.topics-panel,
.chat-card,
.path-card {
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 1.15rem;
  padding: 1.25rem;
  background: var(--surface-color);
  box-shadow: 0 0.7rem 1.7rem rgb(15 23 42 / 6%);
}

.section-heading,
.chat-header,
.tutor-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.8rem;
}

.section-heading {
  align-items: flex-start;
}

.section-heading h2,
.path-card h2 {
  margin: 0.35rem 0 0;
  color: var(--text-primary);
  font-size: 1.3rem;
}

.section-intro,
.selected-topic-note,
.practice-hint {
  margin: 0.8rem 0 0;
  color: var(--text-secondary);
  font-size: 0.86rem;
  line-height: 1.55;
}

.topic-grid {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
}

.topic-choice {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 0.95rem;
  padding: 0.85rem;
  background: var(--page-background);
  color: var(--text-primary);
  cursor: pointer;
  font: inherit;
  text-align: left;
  transition:
    transform 0.2s ease,
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    background-color 0.2s ease;
}

.topic-choice:hover:not(:disabled) {
  border-color: var(--accent-color);
  box-shadow: 0 0.7rem 1.2rem rgb(29 78 216 / 10%);
  transform: translateY(-2px);
}

.topic-choice.selected {
  border-color: var(--accent-color);
  background: var(--nav-hover);
  box-shadow: 0 0 0 3px rgb(29 78 216 / 10%);
}

.topic-choice:disabled {
  cursor: wait;
  opacity: 0.7;
}

.topic-icon {
  display: grid;
  width: 2.7rem;
  height: 2.7rem;
  place-items: center;
  border-radius: 0.85rem;
  background: #e9efff;
  color: var(--accent-color);
  font-size: 1.3rem;
  font-weight: 900;
}

.topic-choice.selected .topic-icon {
  background: var(--accent-color);
  color: #fff;
}

.topic-content {
  display: grid;
  gap: 0.22rem;
  min-width: 0;
}

.topic-content small {
  color: var(--accent-color);
  font-size: 0.62rem;
  font-weight: 900;
  letter-spacing: 0.08em;
}

.topic-content strong {
  color: var(--text-primary);
  font-size: 0.92rem;
}

.topic-content span {
  display: -webkit-box;
  overflow: hidden;
  color: var(--text-secondary);
  font-size: 0.75rem;
  line-height: 1.4;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 1;
  line-clamp: 1;
}

.topic-arrow {
  color: var(--accent-color);
  font-size: 1.1rem;
  font-weight: 900;
  transition: transform 0.2s ease;
}

.topic-choice:hover .topic-arrow,
.topic-choice.selected .topic-arrow {
  transform: translateX(3px);
}

.chat-card {
  min-height: 700px;
}

.tutor-title {
  justify-content: flex-start;
}

.tutor-avatar {
  display: grid;
  width: 2.7rem;
  height: 2.7rem;
  flex: 0 0 auto;
  place-items: center;
  border-radius: 0.9rem;
  background: linear-gradient(135deg, #1d4ed8, #4d8dff);
  box-shadow: 0 0.55rem 1rem rgb(29 78 216 / 20%);
  color: #facc15;
  font-size: 1rem;
  font-weight: 950;
}

.language-switch {
  display: inline-flex;
  overflow: hidden;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  background: var(--page-background);
}

.language-switch button {
  border: 0;
  padding: 0.42rem 0.52rem;
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font: inherit;
  font-size: 0.69rem;
  font-weight: 850;
}

.language-switch button.active {
  background: var(--accent-color);
  color: #fff;
}

.language-switch button:disabled {
  cursor: wait;
  opacity: 0.7;
}

.selected-topic-note {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  margin-top: 1rem;
}

.selected-topic-note strong {
  color: var(--accent-color);
}

.status-dot {
  width: 0.52rem;
  height: 0.52rem;
  flex: 0 0 auto;
  border-radius: 50%;
  background: #22c55e;
}

.chat-box {
  display: grid;
  align-content: start;
  gap: 0.8rem;
  min-height: 360px;
  max-height: 460px;
  margin-top: 0.9rem;
  overflow-y: auto;
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  padding: 0.9rem;
  background:
    radial-gradient(
      circle at 100% 0%,
      rgb(77 141 255 / 10%),
      transparent 12rem
    ),
    var(--page-background);
}

.message {
  width: fit-content;
  min-width: 0;
  max-width: 88%;
  box-sizing: border-box;
  border-radius: 1rem;
  padding: 0.75rem 0.85rem;
  overflow-wrap: anywhere;
  animation: message-enter 0.28s ease-out;
}

.message.assistant {
  border-bottom-left-radius: 0.2rem;
  background: var(--surface-color);
  color: var(--text-primary);
  box-shadow: 0 0.3rem 0.8rem rgb(15 23 42 / 7%);
}

.message.student {
  justify-self: end;
  border-bottom-right-radius: 0.2rem;
  background: var(--accent-color);
  color: #fff;
}

.message-label {
  display: block;
  margin-bottom: 0.2rem;
  color: var(--accent-color);
  font-size: 0.57rem;
  font-weight: 950;
  letter-spacing: 0.09em;
}

.message.student .message-label {
  color: #dbeafe;
}

.student-message-text {
  margin: 0;
  font-size: 0.86rem;
  line-height: 1.55;
  white-space: pre-wrap;
}

.message-content :deep(p) {
  margin: 0;
  font-size: 0.86rem;
  line-height: 1.55;
}

.message-content :deep(h3) {
  margin: 0.8rem 0 0.35rem;
  color: inherit;
  font-size: 0.92rem;
  line-height: 1.35;
}

.message-content :deep(h3:first-child) {
  margin-top: 0;
}

.message-content :deep(strong) {
  font-weight: 850;
}

.message-content :deep(code) {
  border-radius: 0.25rem;
  padding: 0.1rem 0.25rem;
  background: var(--nav-hover);
  font-size: 0.82rem;
}

.message-content :deep(.markdown-list-item) {
  padding-left: 0.15rem;
}

.message-content :deep(.markdown-spacer) {
  height: 0.45rem;
}

.message-content :deep(hr) {
  margin: 0.8rem 0;
  border: 0;
  border-top: 1px solid var(--border-color);
}

.loading-message,
.error-message {
  margin: 0;
  font-size: 0.84rem;
  line-height: 1.5;
}

.loading-message {
  color: var(--text-secondary);
  font-style: italic;
}

.error-message {
  color: #dc2626;
}

.chat-form {
  display: grid;
  gap: 0.5rem;
  margin-top: 0.9rem;
}

.chat-form label {
  color: var(--text-primary);
  font-size: 0.8rem;
  font-weight: 850;
}

.input-wrap {
  position: relative;
}

.chat-form textarea {
  width: 100%;
  box-sizing: border-box;
  min-height: 92px;
  padding: 0.75rem 4.7rem 0.75rem 0.8rem;
  resize: vertical;
  outline: none;
  border: 1px solid var(--border-color);
  border-radius: 0.85rem;
  background: var(--page-background);
  color: var(--text-primary);
  font: inherit;
  font-size: 0.84rem;
}

.chat-form textarea:focus {
  border-color: var(--accent-color);
  box-shadow: 0 0 0 3px rgb(29 78 216 / 12%);
}

.chat-form button {
  position: absolute;
  right: 0.45rem;
  bottom: 0.45rem;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border: 0;
  border-radius: 0.62rem;
  padding: 0.55rem 0.65rem;
  background: var(--accent-color);
  color: #fff;
  cursor: pointer;
  font: inherit;
  font-size: 0.74rem;
  font-weight: 850;
}

.chat-form button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.learning-sidebar {
  display: grid;
  gap: 1rem;
}

.practice-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.55rem;
  width: 100%;
  box-sizing: border-box;
  margin-top: 1.3rem;
  border-radius: 0.75rem;
  padding: 0.8rem 1rem;
  background: var(--accent-color);
  color: #fff;
  font-size: 0.86rem;
  font-weight: 850;
  text-decoration: none;
  transition:
    transform 0.2s ease,
    background-color 0.2s ease,
    box-shadow 0.2s ease;
}

.practice-button:hover {
  background: var(--accent-hover);
  box-shadow: 0 0.7rem 1.3rem rgb(29 78 216 / 22%);
  transform: translateY(-2px);
}

.practice-hint {
  padding-top: 0.4rem;
}

.chat-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.7rem;
  margin-bottom: 0.85rem;
}

.chat-history {
  margin-bottom: 1.2rem;
  border: 1px solid var(--border-color);
  border-radius: 0.85rem;
  padding: 0.9rem;
  background: var(--page-background);
}

.chat-history summary {
  color: var(--text-primary);
  cursor: pointer;
  font-size: 0.85rem;
  font-weight: 800;
}

.history-intro,
.history-empty {
  margin: 0.75rem 0;
  color: var(--text-secondary);
  font-size: 0.78rem;
  line-height: 1.5;
}

.history-list {
  display: grid;
  gap: 0.55rem;
  max-height: 17rem;
  overflow-y: auto;
}

.history-item {
  display: grid;
  gap: 0.3rem;
  min-width: 0;
  border: 1px solid var(--border-color);
  border-radius: 0.65rem;
  padding: 0.75rem;
  background: var(--surface-color);
  color: var(--text-primary);
  cursor: pointer;
  font: inherit;
  text-align: left;
  overflow-wrap: anywhere;
}

.history-item strong {
  font-size: 0.82rem;
}

.history-item span,
.history-item small {
  color: var(--text-secondary);
  font-size: 0.72rem;
}

.history-item:hover:not(:disabled),
.history-item.active {
  border-color: var(--accent-color);
  background: var(--nav-hover);
}

.history-action {
  border: 1px solid var(--border-color);
  border-radius: 0.6rem;
  padding: 0.5rem 0.7rem;
  background: var(--surface-color);
  color: var(--accent-color);
  cursor: pointer;
  font: inherit;
  font-size: 0.76rem;
  font-weight: 800;
}

.history-action:disabled,
.history-item:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.history-action:focus-visible,
.history-item:focus-visible,
.chat-history summary:focus-visible,
.practice-button:focus-visible,
.topic-choice:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.history-footer {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: 0.65rem;
}

.chat-history > .loading-message {
  margin-top: 0.65rem;
}

.tutor-mode-controls {
  display: grid;
  gap: 0.55rem;
  margin-top: 1rem;
}

.tutor-mode-controls .eyebrow,
.tutor-mode-controls .practice-hint {
  margin: 0;
}

.tutor-mode-controls .language-switch {
  justify-self: start;
  max-width: 100%;
}

.study-level-card {
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  padding: 1.5rem;
  background: var(--surface-color);
  color: var(--text-primary);
}

.study-level-card h2 {
  margin: 0.65rem 0;
}

.study-level-card > p:not(.eyebrow) {
  color: var(--text-secondary);
  line-height: 1.6;
}

.study-level-card form {
  display: grid;
  gap: 0.85rem;
  max-width: 24rem;
}

.study-level-card label {
  font-weight: 700;
}

.study-level-card select {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid var(--border-color);
  border-radius: 0.7rem;
  padding: 0.85rem;
  background: var(--page-background);
  color: var(--text-primary);
  font: inherit;
}

.study-level-card select:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

.study-level-card button {
  justify-self: start;
}

:global(.dark-theme) .welcome-card {
  border-color: #715d1f;
  background:
    radial-gradient(
      circle at 72% 0%,
      rgb(255 255 255 / 10%),
      transparent 18rem
    ),
    linear-gradient(120deg, #5d4d18, #352f22 55%, #132442);
}

:global(.dark-theme) .welcome-card h1 {
  color: #fff;
}

:global(.dark-theme) .welcome-card p:not(.hero-label) {
  color: #e2e8f0;
}

:global(.dark-theme) .topic-icon {
  background: #1b3156;
}

@media (max-width: 1280px) {
  .learning-layout {
    grid-template-columns:
      minmax(0, 1fr)
      minmax(340px, 0.9fr);
  }

  .learning-sidebar {
    grid-column: 1 / -1;
  }
}

@media (max-width: 860px) {
  .learning-layout,
  .learning-sidebar {
    grid-template-columns: 1fr;
  }

  .learning-sidebar {
    grid-column: auto;
  }

  .chat-card {
    min-height: auto;
  }
}

@media (max-width: 620px) {
  .welcome-card {
    align-items: flex-start;
    flex-direction: column;
    padding: 1.35rem;
  }

  .hero-visual {
    align-self: flex-end;
    width: 9rem;
    height: 7rem;
  }

  .hero-code {
    width: 5.5rem;
    height: 5.5rem;
    border-radius: 1.5rem;
    font-size: 1.55rem;
  }

  .hero-book {
    width: 3.2rem;
    height: 2.4rem;
  }

  .chat-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .language-switch {
    align-self: flex-start;
  }
}

@media (prefers-reduced-motion: reduce) {
  .message {
    animation: none;
  }
}
.new-chat-button {
  border-color: transparent;
  background: var(--accent-color);
  color: #fff;
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.new-chat-button:hover:not(:disabled) {
  background: var(--accent-hover);
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.new-chat-button:active:not(:disabled),
.practice-button:active {
  transform: scale(0.98);
}

.topic-choice.selected:hover:not(:disabled) {
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
}
.chat-form button {
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.chat-form button:hover:not(:disabled) {
  background: var(--accent-hover);
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.chat-form button:active:not(:disabled) {
  transform: scale(0.98);
}

.chat-form button:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}
/* Compact tutor header */
.tutor-page-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
}

.tutor-page-heading .eyebrow {
  color: #800000;
}

.tutor-page-heading h1 {
  margin: 0.4rem 0 0;
  color: var(--text-primary);
  font-size: clamp(1.5rem, 3vw, 2rem);
  line-height: 1.2;
}

.tutor-page-intro {
  margin: 0.6rem 0 0;
  color: var(--text-secondary);
  line-height: 1.7;
}

.tutor-dashboard-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.75rem 1rem;
  border-radius: 0.65rem;
  background: #2450db;
  color: #fff;
  font-weight: 700;
  text-decoration: none;
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.tutor-dashboard-link:hover {
  background: #1d3fb8;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

/* Subject upore, chat niche full width */
.home-page .learning-layout {
  grid-template-columns: minmax(0, 1fr);
}

.home-page .topics-panel {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(240px, 360px);
  align-items: center;
  column-gap: 1.5rem;
  row-gap: 0.5rem;
  padding: 1rem 1.25rem;
}

.topics-panel .section-heading {
  grid-column: 1;
  grid-row: 1;
}

.topics-panel > .section-intro {
  grid-column: 1;
  grid-row: 2;
  margin: 0;
}

.topics-panel .topic-grid {
  grid-column: 2;
  grid-row: 1 / span 2;
  margin: 0;
}

.home-page .chat-card {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
}

.home-page .chat-box {
  min-height: 420px;
  max-height: 65vh;
}

/* Maira panel-er maroon theme */
.home-page .chat-card {
  --accent-color: #800000;
  --accent-hover: #650000;
  --nav-hover: #f8e9ec;
}

.home-page .chat-card .tutor-avatar {
  background: linear-gradient(135deg, #800000, #a83248);
  box-shadow: 0 0.55rem 1rem rgb(128 0 0 / 20%);
}

.home-page .chat-box {
  background:
    radial-gradient(circle at 100% 0%, rgb(128 0 0 / 8%), transparent 15rem),
    var(--page-background);
}

.home-page .chat-card .new-chat-button,
.home-page .chat-card .chat-form button {
  background: #800000;
  border-color: #800000;
  color: #fff;
}

.home-page .chat-card .new-chat-button:hover:not(:disabled),
.home-page .chat-card .chat-form button:hover:not(:disabled) {
  background: #650000;
  border-color: #650000;
  box-shadow: 0 0.6rem 1rem rgb(128 0 0 / 20%);
}

.home-page .chat-card .language-switch button.active {
  background: #800000;
  color: #fff;
}

.tutor-dashboard-link:focus-visible {
  outline: 2px solid #2450db;
  outline-offset: 3px;
}

/* Dark mode-e readable maroon accents */
:global(.dark-theme) .home-page .chat-card {
  --accent-color: #f0a6b5;
  --accent-hover: #ffd1db;
  --nav-hover: #3b202d;
}

:global(.dark-theme) .tutor-page-heading .eyebrow {
  color: #f0a6b5;
}

@media (max-width: 680px) {
  .home-page .topics-panel {
    grid-template-columns: minmax(0, 1fr);
    gap: 0.75rem;
  }

  .topics-panel .section-heading,
  .topics-panel > .section-intro,
  .topics-panel .topic-grid {
    grid-column: 1;
    grid-row: auto;
  }

  .home-page .chat-box {
    min-height: 320px;
    max-height: 60vh;
  }
}
/* Dashboard-er font, colour variables ar white surfaces */
.home-page {
  font-family: system-ui, sans-serif;
}

.home-page .learning-layout.tutor-workspace {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  min-width: 0;
}

.tutor-workspace *,
.tutor-workspace *::before,
.tutor-workspace *::after {
  box-sizing: border-box;
}

.subject-toolbar,
.tutor-stage,
.tutor-composer {
  border: 1px solid var(--border-color);
  border-radius: 1rem;
  background: var(--surface-color);
  color: var(--text-primary);
  box-shadow: 0 0.35rem 1rem rgb(29 78 216 / 5%);
}

.subject-toolbar,
.subject-control,
.toolbar-actions,
.tutor-mode-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.65rem;
}

.subject-toolbar {
  justify-content: space-between;
  padding: 0.7rem 1rem;
  flex-shrink: 0;
}

.subject-control {
  min-width: 0;
}

.subject-control select {
  max-width: 18rem;
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--border-color);
  border-radius: 99px;
  background: var(--surface-color);
  color: var(--text-primary);
  font: inherit;
  font-size: 0.82rem;
}

.tutor-switch {
  display: inline-flex;
  max-width: 100%;
  padding: 0.2rem;
  border: 1px solid var(--border-color);
  border-radius: 99px;
  background: var(--page-background);
}

.tutor-switch button {
  padding: 0.45rem 0.75rem;
  border: 0;
  border-radius: 99px;
  background: transparent;
  color: var(--text-primary);
  font: inherit;
  font-size: 0.78rem;
  font-weight: 700;
  cursor: pointer;
}

.tutor-switch button.active {
  background: var(--accent-color);
  color: #fff;
}

.tutor-outline {
  padding: 0.55rem 0.8rem;
  border: 1px solid var(--border-color);
  border-radius: 99px;
  background: var(--surface-color);
  color: var(--text-primary);
  font: inherit;
  font-size: 0.8rem;
  font-weight: 700;
  cursor: pointer;
}

.tutor-stage {
  display: flex;
  flex-direction: column;
  min-width: 0;
  height: 25rem;
  padding: 0.85rem;
}

.tutor-stage-heading {
  flex-shrink: 0;
  text-align: left;
}

.tutor-stage-heading h2 {
  margin: 0;
  font-size: 1.1rem;
}

.tutor-stage-heading p {
  margin: 0.2rem 0 0;
  color: var(--text-secondary);
  font-size: 0.62rem;
  font-weight: 700;
  letter-spacing: 0.12em;
}

.welcome-state .tutor-stage-heading {
  text-align: center;
}

.tutor-welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.65rem;
  flex: 1;
  min-height: 0;
  padding: 0.5rem;
  text-align: center;
}

.tutor-orb {
  width: clamp(3rem, 9dvh, 6rem);
  aspect-ratio: 1;
  flex-shrink: 0;
  border-radius: 50%;
  border: 1px solid #b7d7ff;
  background:
    radial-gradient(
      ellipse at 35% 20%,
      #fff 0%,
      rgb(255 255 255 / 90%) 10%,
      transparent 30%
    ),
    radial-gradient(ellipse at 75% 25%, #c4f7ff, transparent 40%),
    linear-gradient(
      165deg,
      #badfff,
      #fff 35%,
      #3298fa 55%,
      #e7f1ff 83%,
      #adc8ff
    );
  box-shadow:
    inset -0.3rem -0.3rem 0.7rem rgb(80 118 230 / 20%),
    0 0.35rem 1rem rgb(63 130 247 / 18%);
}

.tutor-welcome h2 {
  margin: 0;
  color: var(--text-primary);
  font-size: clamp(1.45rem, 2.2vw, 2.1rem);
  line-height: 1.2;
}

.tutor-welcome > p {
  margin: 0;
  color: var(--text-secondary);
  font-size: 1rem;
}

.tutor-topic-status {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  color: var(--text-secondary);
  font-size: 0.8rem;
}

.tutor-messages {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.8rem;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  margin-top: 0.65rem;
  padding: 0.5rem;
  scrollbar-gutter: stable;
}

.tutor-messages .message {
  flex-shrink: 0;
  max-width: 90%;
}

.tutor-messages .message.assistant {
  border: 1px solid var(--border-color);
  background: var(--page-background);
}

.tutor-messages .message.student {
  align-self: flex-end;
  background: var(--accent-color);
}

.tutor-history {
  min-width: 0;
  flex-shrink: 0;
}

.tutor-history-heading,
.tutor-history-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.tutor-history-heading {
  margin-bottom: 0.5rem;
}

.tutor-history-heading h2 {
  margin: 0;
  color: var(--accent-color);
  font-size: 1rem;
}

.tutor-text-button {
  padding: 0.1rem;
  border: 0;
  background: transparent;
  color: var(--accent-color);
  font: inherit;
  font-size: 0.78rem;
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}

.tutor-history-grid {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: calc((100% - 1.5rem) / 3);
  align-items: stretch;
  gap: 0.75rem;
  overflow-x: auto;
  padding: 0.2rem 0.1rem 0.4rem;
}

.tutor-history-grid .history-item {
  display: flex;
  flex-direction: column;
  gap: 0.18rem;
  min-width: 0;
  padding: 0.7rem 0.8rem;
  border-radius: 1rem;
  background: var(--surface-color);
  box-shadow: 0 0.3rem 0.7rem rgb(29 78 216 / 5%);
}

.tutor-history-grid .history-item strong {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 1;
  line-clamp: 1;
  overflow: hidden;
}

.tutor-history-grid .history-item small {
  margin-top: auto;
}

.tutor-composer {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  flex-shrink: 0;
  padding: 0.85rem 1rem;
}

.tutor-composer > label {
  font-size: 0.95rem;
  font-weight: 800;
}

.tutor-composer textarea {
  width: 100%;
  min-height: 3.4rem;
  max-height: 5rem;
  resize: none;
  padding: 0.65rem 0.8rem;
  border: 1px solid var(--border-color);
  border-radius: 0.75rem;
  background: var(--surface-color);
  color: var(--text-primary);
  font: inherit;
  font-size: 0.88rem;
  line-height: 1.45;
}

.tutor-composer textarea::placeholder {
  color: var(--text-secondary);
  opacity: 1;
}

.tutor-composer-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.tutor-mode-settings {
  min-width: 0;
}

.tutor-mode-settings > small {
  display: block;
  margin-top: 0.25rem;
  color: var(--text-secondary);
  font-size: 0.68rem;
}

.tutor-ask-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-width: 7rem;
  flex-shrink: 0;
  padding: 0.65rem 1.1rem;
  border: 0;
  border-radius: 0.7rem;
  background: var(--accent-color);
  color: #fff;
  font: inherit;
  font-weight: 750;
  cursor: pointer;
}

.tutor-ask-button,
.tutor-outline {
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.tutor-ask-button:hover:not(:disabled),
.tutor-outline:hover:not(:disabled) {
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.tutor-ask-button:hover:not(:disabled) {
  background: var(--accent-hover);
}

.tutor-ask-button:active:not(:disabled),
.tutor-outline:active:not(:disabled) {
  transform: scale(0.98);
}

.tutor-workspace button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.tutor-workspace button:focus-visible,
.tutor-workspace select:focus-visible,
.tutor-workspace textarea:focus-visible,
.tutor-messages:focus-visible,
.tutor-history-grid:focus-visible {
  outline: 2px solid var(--accent-color);
  outline-offset: 3px;
}

/* Desktop-e outer page screen-er moddhe thakbe */
@media (min-width: 1100px) {
  :global(.has-sidebar:has(.home-page) .app-content) {
    display: flex;
    flex-direction: column;
    height: 100dvh;
    min-height: 0;
    box-sizing: border-box;
  }

  :global(.has-sidebar:has(.home-page) .app-topbar) {
    position: relative;
    flex-shrink: 0;
    margin-bottom: 0.5rem;
  }

  :global(.has-sidebar:has(.home-page) .page-transition-wrapper) {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
  }

  .home-page {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
    gap: 0.65rem;
  }

  .tutor-page-heading {
    flex-shrink: 0;
  }

  .tutor-page-heading h1 {
    font-size: 1.4rem;
  }

  .tutor-page-intro {
    margin-top: 0.25rem;
    font-size: 0.8rem;
  }

  .home-page .learning-layout.tutor-workspace {
    flex: 1;
    min-height: 0;
    gap: 0.65rem;
  }

  .tutor-stage {
    flex: 1;
    height: auto;
    min-height: 0;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .subject-toolbar,
  .tutor-composer {
    padding: 0.55rem 0.75rem;
  }

  .tutor-welcome {
    gap: 0.35rem;
  }

  .tutor-welcome h2 {
    font-size: 1.4rem;
  }

  .tutor-welcome > p {
    font-size: 0.8rem;
  }

  .tutor-orb {
    width: 2.8rem;
  }

  .tutor-history-grid .history-item {
    padding: 0.45rem 0.65rem;
  }

  .tutor-composer textarea {
    height: 2.8rem;
    min-height: 2.8rem;
  }
}

@media (max-width: 680px) {
  .toolbar-actions {
    width: 100%;
  }

  .tutor-history-grid {
    grid-auto-columns: 80%;
  }

  .tutor-composer-footer {
    align-items: flex-end;
  }

  .tutor-mode-row {
    align-items: flex-start;
    flex-direction: column;
  }

  .tutor-switch button {
    padding: 0.4rem 0.55rem;
    font-size: 0.7rem;
  }

  .tutor-ask-button {
    min-width: 4.5rem;
    padding-inline: 0.75rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .tutor-ask-button,
  .tutor-outline {
    transition: none;
  }

  .tutor-ask-button:hover:not(:disabled),
  .tutor-outline:hover:not(:disabled),
  .tutor-ask-button:active:not(:disabled),
  .tutor-outline:active:not(:disabled) {
    transform: none;
  }
}
/* Shob tutor section eki full width pabe */
.home-page .learning-layout.tutor-workspace {
  width: 100%;
  align-items: stretch;
}

.tutor-workspace > * {
  width: 100%;
  min-width: 0;
}

.home-page > .tutor-page-heading h1 {
  margin: 0;
  font-size: 1.45rem;
  line-height: 1.25;
}

/* Welcome content-er spacing */
.tutor-stage-heading {
  flex-shrink: 0;
  padding-bottom: 0.5rem;
}

.tutor-welcome {
  gap: 0.5rem;
}

.tutor-welcome > p {
  line-height: 1.4;
}

/* Notifications header-er dan pashe thakbe */
@media (min-width: 1100px) {
  :global(.has-sidebar:has(.home-page) .app-content) {
    position: relative;
  }

  :global(.has-sidebar:has(.home-page) .app-topbar) {
    position: absolute;
    top: 1rem;
    right: 1rem;
    margin: 0;
  }

  .home-page > .tutor-page-heading {
    display: flex;
    align-items: center;
    min-height: 3.25rem;
    padding-inline-end: 14rem;
    box-sizing: border-box;
  }
}
/* Approved Tutor layout */

.home-page .learning-layout.tutor-workspace {
  gap: 1rem;
}

/* Visual order: welcome/chat, settings, history, composer */

.tutor-workspace > .tutor-stage {
  order: 1;
}

.tutor-workspace > .subject-toolbar {
  order: 2;
}

.tutor-workspace > .tutor-history {
  order: 3;
}

.tutor-workspace > .tutor-composer {
  order: 4;
}

.tutor-stage {
  position: relative;
  isolation: isolate;
  height: 25rem;
  padding: 1rem 1.25rem;
  border-radius: 1.2rem;
}

/* Blue welcome panel */

.tutor-stage.welcome-state {
  border-color: #1268ef;
  background: linear-gradient(110deg, #0646f5, #168cf7);
  box-shadow: 0 0.5rem 1.2rem rgb(29 78 216 / 12%);
  overflow: hidden;
}

.tutor-stage.welcome-state::before,
.tutor-stage.welcome-state::after {
  content: "";
  position: absolute;
  z-index: -1;
  width: 25rem;
  height: 25rem;
  border: 1px solid rgb(255 255 255 / 16%);
  border-radius: 50%;
  background: rgb(255 255 255 / 9%);
  pointer-events: none;
}

.tutor-stage.welcome-state::before {
  top: -17rem;
  left: -9rem;
  box-shadow: 0 0 0 2rem rgb(255 255 255 / 5%);
}

.tutor-stage.welcome-state::after {
  right: -13rem;
  bottom: -20rem;
  box-shadow: 0 0 0 2rem rgb(255 255 255 / 5%);
}

.tutor-stage-heading,
.welcome-state .tutor-stage-heading {
  text-align: left;
  padding-bottom: 0.3rem;
}

.tutor-stage-heading h1 {
  margin: 0;
  color: var(--text-primary);
  font-size: 1.1rem;
  font-weight: 850;
  line-height: 1.3;
}

.welcome-state .tutor-stage-heading h1 {
  color: #facc15;
  font-size: 0.95rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.tutor-stage-heading p {
  margin-top: 0.25rem;
  color: var(--text-secondary);
  font-size: 0.75rem;
  letter-spacing: 0;
}

.tutor-welcome {
  gap: 0.6rem;
  padding: 0.5rem 1rem 1rem;
}

.tutor-welcome .tutor-orb {
  width: clamp(3rem, 8dvh, 4.5rem);
  margin-bottom: 0.1rem;
  border-color: rgb(255 255 255 / 75%);
  box-shadow:
    inset -0.3rem -0.3rem 0.7rem rgb(80 118 230 / 20%),
    0 0.5rem 1.5rem rgb(0 35 140 / 20%);
}

.tutor-welcome > .maira-welcome-label {
  margin: 0;
  color: #facc15;
  font-size: 0.85rem;
  font-weight: 850;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.tutor-welcome h2 {
  color: #facc15;
  font-size: clamp(1.65rem, 3vw, 2.6rem);
  font-weight: 800;
  line-height: 1.2;
}

.tutor-welcome > p:not(.maira-welcome-label) {
  color: #fff;
  font-size: 0.95rem;
  line-height: 1.6;
}

.tutor-topic-status {
  justify-content: center;
  flex-wrap: wrap;
  margin-top: 0.25rem;
  padding: 0.45rem 0.85rem;
  border: 1px solid rgb(255 255 255 / 70%);
  border-radius: 99px;
  background: #fff;
  color: #172554;
  font-size: 0.75rem;
  line-height: 1.5;
}

.tutor-topic-status .status-dot {
  display: inline-block;
  width: 0.5rem;
  height: 0.5rem;
  flex: 0 0 auto;
  border-radius: 50%;
  background: #22c55e;
}

/* Subject controls below the welcome/chat panel */

.subject-toolbar {
  padding: 0.8rem 1rem;
}

.subject-control {
  gap: 0.75rem;
}

.subject-control .eyebrow {
  margin: 0;
}

.subject-control select {
  min-width: 9rem;
  border-radius: 0.65rem;
}

.toolbar-actions {
  margin-left: auto;
}

.tutor-outline {
  border-radius: 0.7rem;
  color: var(--accent-color);
}

/* Compact conversation history */

.tutor-history-heading h2 {
  color: var(--text-primary);
  font-size: 1.1rem;
}

.tutor-history-heading {
  margin-bottom: 0.65rem;
}

.tutor-history-grid .history-item {
  gap: 0.25rem;
  padding: 0.8rem 1rem;
}

.tutor-history-grid .history-item strong {
  -webkit-line-clamp: 2;
  line-clamp: 2;
  line-height: 1.45;
}

/* Question composer */

.tutor-composer {
  padding: 1rem;
  border-radius: 1.1rem;
}

.tutor-composer textarea {
  background: var(--page-background);
}

.tutor-composer-footer {
  margin-top: 0.15rem;
}

.tutor-ask-button {
  min-width: 7rem;
}

/* Active conversation stays readable */

.tutor-stage:not(.welcome-state) {
  background: var(--surface-color);
}

.tutor-messages .message {
  min-width: 0;
}

.tutor-messages .message.assistant {
  color: var(--text-primary);
}

.tutor-messages .message.student {
  color: #fff;
}

@media (min-width: 1100px) {
  /* Account and bell stay in their own topbar row */
  :global(.has-sidebar:has(.home-page) .app-topbar) {
    position: relative;
    top: auto;
    right: auto;
    flex-shrink: 0;
    margin: 0 0 0.75rem;
  }

  .home-page .learning-layout.tutor-workspace {
    gap: 0.85rem;
  }

  .tutor-stage {
    flex: 1;
    height: auto;
    min-height: 0;
  }

  .tutor-composer textarea {
    min-height: 3.4rem;
    max-height: 5rem;
  }

  .tutor-history-grid {
    max-height: 10rem;
    overflow-y: auto;
  }
}

@media (min-width: 1100px) and (max-height: 780px) {
  .home-page .learning-layout.tutor-workspace {
    gap: 0.6rem;
  }

  .tutor-stage {
    padding: 0.65rem 1rem;
  }

  .tutor-welcome {
    gap: 0.35rem;
    padding: 0.25rem 0.5rem;
  }

  .tutor-welcome .tutor-orb {
    width: 2.8rem;
  }

  .tutor-welcome h2 {
    font-size: 1.65rem;
  }

  .tutor-welcome > p:not(.maira-welcome-label) {
    font-size: 0.8rem;
  }

  .tutor-topic-status {
    padding: 0.3rem 0.65rem;
    font-size: 0.68rem;
  }

  .subject-toolbar,
  .tutor-composer {
    padding: 0.65rem 0.85rem;
  }

  .tutor-history-grid .history-item {
    padding: 0.5rem 0.7rem;
  }

  .tutor-composer textarea {
    height: 2.8rem;
    min-height: 2.8rem;
  }
}

@media (max-width: 680px) {
  .tutor-stage {
    height: 23rem;
    padding: 1rem;
  }

  .tutor-welcome {
    padding-inline: 0;
  }

  .subject-control,
  .toolbar-actions {
    width: 100%;
  }

  .toolbar-actions {
    margin-left: 0;
  }

  .subject-control select {
    flex: 1;
    max-width: none;
  }
}
</style>
