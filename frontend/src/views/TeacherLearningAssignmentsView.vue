<script setup>
import TeacherLearningAssignmentForm from "../components/TeacherLearningAssignmentForm.vue";
import TeacherLearningAssignmentReviews from "../components/TeacherLearningAssignmentReviews.vue";
</script>

<template>
  <main class="learning-page">
    <header class="learning-hero">
      <div>
        <p class="eyebrow">TEACHER WORKSPACE</p>
        <h1>Written Exam</h1>
        <p>
          Create written and practical tasks, review submissions, and give
          feedback.
        </p>
      </div>
      <svg
        class="hero-art"
        viewBox="0 0 245 105"
        fill="none"
        aria-hidden="true"
      >
        <ellipse cx="126" cy="96" rx="102" ry="7" fill="#113397" opacity=".5" />
        <path
          d="M1 92C75 34 166 101 244 36"
          stroke="#ffd24b"
          stroke-width="3"
        />
        <g transform="rotate(7 155 50)">
          <rect x="104" y="9" width="91" height="85" rx="12" fill="#d4e6ff" />
          <rect
            x="99"
            y="4"
            width="91"
            height="85"
            rx="12"
            fill="#153ec4"
            stroke="#72afff"
            stroke-width="2"
          />
          <path
            d="m120 36 24-11 25 11-25 11zM131 44v11q13 9 27 0V44"
            fill="#ffd450"
          />
          <path
            d="M103 18q-15-7-14 7m14 13q-15-7-14 7m14 13q-15-7-14 7"
            stroke="#ffd450"
            stroke-width="4"
            stroke-linecap="round"
          />
        </g>
        <path d="m185 83 28-65 12 5-28 65-16 9z" fill="#ffd450" />
        <path d="m185 83 12 5-16 9z" fill="#ffedb1" />
        <rect
          x="38"
          y="58"
          width="69"
          height="36"
          rx="9"
          fill="#737aff"
          stroke="#d8e6ff"
          stroke-width="2"
        />
        <path
          d="m59 68-7 5 7 5m15-10 7 5-7 5m-7-11-4 12m-10 7h39"
          stroke="#ffe071"
          stroke-width="2.5"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </header>

    <div class="assignment-workspace">
      <TeacherLearningAssignmentForm />
      <TeacherLearningAssignmentReviews />
    </div>
  </main>
</template>

<style scoped>
.learning-page {
  width: 100%;
  max-width: 100rem;
  min-width: 0;
  margin-inline: auto;
  padding: 0.55rem clamp(0.75rem, 1.5vw, 1.25rem);
  box-sizing: border-box;
}

.learning-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 1rem;
  margin-bottom: 0.75rem;
  padding: 0.7rem clamp(1rem, 3vw, 2rem);
  border-radius: 1.15rem;
  color: #fff;
  background: linear-gradient(110deg, #1a2eb0, #1053ed 55%, #118cea);
}

.learning-hero p {
  margin: 0;
}

.learning-hero .eyebrow {
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.09em;
}

.learning-hero h1 {
  margin: 0.15rem 0 0.25rem;
  color: #ffd450;
  font-size: clamp(1.65rem, 3.3vw, 2.85rem);
  line-height: 1.1;
}

.hero-art {
  display: block;
  width: clamp(8rem, 16vw, 14rem);
}

.assignment-workspace {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
}

.assignment-workspace > * {
  min-width: 0;
}

.assignment-workspace :deep(.learning-panel),
.assignment-workspace :deep(.learning-reviews) {
  max-height: none;
  overflow: visible;
}

.assignment-workspace :deep(.assignment-review-list) {
  max-height: none;
  max-block-size: none;
  overflow: visible;
  scrollbar-gutter: auto;
  padding-inline-end: 0;
}

.learning-page :deep(button) {
  border: 1px solid #2450db;
  border-radius: 0.65rem;
  padding: 0.46rem 0.72rem;
  background: #2450db;
  color: #fff;
  font: inherit;
  font-size: 0.86rem;
  font-weight: 700;
  cursor: pointer;
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.2s ease;
}

.learning-page :deep(button:hover:not(:disabled)) {
  border-color: #1d3fb8;
  background: #1d3fb8;
  color: #fff;
  box-shadow: 0 0.6rem 1rem rgb(30 64 175 / 20%);
  transform: translateY(-2px);
}

.learning-page :deep(button:active:not(:disabled)) {
  transform: scale(0.98);
}

.learning-page :deep(button:focus-visible) {
  outline: 2px solid #2450db;
  outline-offset: 3px;
}

.learning-page :deep(button:disabled) {
  opacity: 0.55;
  cursor: not-allowed;
}

@media (min-width: 1100px) {
  .learning-hero {
    margin-bottom: 0.6rem;
    padding-block: 0.45rem;
  }

  .learning-hero h1 {
    font-size: clamp(1.8rem, 3vw, 2.5rem);
  }

  .hero-art {
    width: 11rem;
  }

  .learning-page :deep(.form-grid > label),
  .learning-page :deep(.reference-controls > label) {
    display: grid;
    grid-template-columns: 7.25rem minmax(0, 1fr);
    align-items: center;
  }
}

@media (max-width: 640px) {
  .learning-hero {
    grid-template-columns: minmax(0, 1fr);
  }

  .hero-art {
    display: none;
  }
}
</style>
