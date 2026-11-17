<script setup>
import { computed, ref } from "vue";
import SidebarIcon from "../components/SidebarIcon.vue";

const plans = [
  {
    id: "trial",
    name: "Free Trial",
    price: "৳0",
    subtitle: "Try quizzes and the AI tutor",
    button: "Select Free Trial",
  },
  {
    id: "pro",
    name: "Pro",
    price: "৳5,300",
    subtitle: "Up to 10 students",
    button: "Select Pro",
  },
  {
    id: "pro-max",
    name: "Pro Max",
    price: "৳6,300",
    subtitle: "Up to 20 students",
    button: "Select Pro Max",
  },
];

const features = [
  {
    name: "Topic-Based Practice Quizzes",
    description: "Students choose an ICT topic and get 5 questions per quiz.",
    trial: "3 quiz sets",
    ai: true,
  },
  {
    name: "Ask the AI Tutor",
    description: "Students get a lesson-based explanation for each question.",
    trial: "3 question–reply exchanges",
    ai: true,
  },
  {
    name: "Create & Assign Class Quizzes",
    description: "Teachers generate, review and assign quizzes to students.",
    trial: "3 teacher quiz sets",
    ai: true,
  },
  {
    name: "Model Answers for Written Assignments",
    description: "Teachers draft sample answers and marking points.",
    trial: null,
    ai: true,
  },
  {
    name: "Feedback on Student Answers",
    description: "Teachers draft feedback and review it before sharing.",
    trial: null,
    ai: true,
  },
  {
    name: "Weekly Progress Emails for Parents",
    description: "Parents receive a weekly summary of their child's progress.",
    trial: null,
    ai: false,
  },
  {
    name: "Teacher–Student Messaging",
    description: "Teachers and students can message each other in the app.",
    trial: null,
    ai: false,
  },
];

const paidLimits = {
  pro: "10/day · 300/month",
  "pro-max": "20/day · 600/month",
};

const selectedPlanId = ref(null);
const selectedPlan = computed(() =>
  plans.find((plan) => plan.id === selectedPlanId.value),
);

function allowance(feature, planId) {
  if (planId === "trial") {
    return feature.trial ?? "Unavailable";
  }

  return feature.ai ? paidLimits[planId] : "Included";
}
</script>

<template>
  <section class="pricing-page" aria-labelledby="pricing-title">
    <header class="pricing-hero">
      <div>
        <p class="eyebrow">COACHING CENTRE</p>
        <h1 id="pricing-title">Plans &amp; Pricing</h1>
        <p class="hero-description">One monthly bill per coaching centre.</p>
      </div>

      <span class="hero-icon" aria-hidden="true">
        <SidebarIcon name="pricing" />
      </span>
    </header>

    <div
      class="pricing-comparison"
      role="region"
      aria-label="Scrollable plan comparison"
      tabindex="0"
    >
      <table class="pricing-table">
        <thead>
          <tr>
            <th scope="col" class="features-heading">
              <strong>Compare plans</strong>
              <span>Features and usage limits</span>
            </th>

            <th
              v-for="plan in plans"
              :key="plan.id"
              scope="col"
              :class="{ 'pro-max-heading': plan.id === 'pro-max' }"
            >
              <span class="plan-name">{{ plan.name }}</span>
              <span class="plan-price">
                {{ plan.price }}
                <small v-if="plan.id !== 'trial'">/ month</small>
              </span>
              <span class="plan-subtitle">{{ plan.subtitle }}</span>
            </th>
          </tr>
        </thead>

        <tbody>
          <tr v-for="feature in features" :key="feature.name">
            <th scope="row">
              <strong>{{ feature.name }}</strong>
              <span>{{ feature.description }}</span>
            </th>

            <td v-for="plan in plans" :key="plan.id">
              <span
                class="allowance"
                :class="{
                  'is-included': plan.id !== 'trial' && !feature.ai,
                  'is-unavailable': plan.id === 'trial' && !feature.trial,
                }"
              >
                {{ allowance(feature, plan.id) }}
              </span>
            </td>
          </tr>
        </tbody>

        <tfoot>
          <tr>
            <td class="action-label">Preview plan selection</td>
            <td v-for="plan in plans" :key="plan.id">
              <button
                type="button"
                :class="{ 'outline-button': plan.id === 'trial' }"
                :aria-pressed="selectedPlanId === plan.id"
                @click="selectedPlanId = plan.id"
              >
                {{ plan.button }}
              </button>
            </td>
          </tr>
        </tfoot>
      </table>
    </div>

    <p class="quota-note">
      Trial allowances apply once per centre. Paid AI limits apply separately to
      each feature and are shared across the batch.
    </p>

    <p class="selection-message" role="status">
      <template v-if="selectedPlan">
        {{ selectedPlan.name }} selected for preview. Checkout is not connected.
      </template>
    </p>
  </section>
</template>

<style scoped>
.pricing-page {
  width: 100%;
  max-width: 100rem;
  min-width: 0;
  margin-inline: auto;
  padding: 0.6rem clamp(0.75rem, 1.6vw, 1.5rem) 1.25rem;
  box-sizing: border-box;
}

.pricing-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1rem;
  padding: 1rem clamp(1rem, 3vw, 2rem);
  border-radius: 1.15rem;
  background: linear-gradient(110deg, #1a2eb0, #1053ed 55%, #118cea);
  color: #fff;
}

.pricing-hero h1 {
  margin: 0.15rem 0 0.35rem;
  color: #ffd450;
  font-size: clamp(1.8rem, 3.5vw, 3rem);
  line-height: 1.1;
}

.eyebrow {
  margin: 0;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

.hero-description {
  margin: 0;
  line-height: 1.45;
}

.hero-icon {
  display: grid;
  flex-shrink: 0;
  width: 4.6rem;
  aspect-ratio: 1;
  place-items: center;
  border: 1px solid rgb(255 255 255 / 35%);
  border-radius: 1rem;
  background: rgb(255 255 255 / 14%);
  color: #ffd450;
}

.hero-icon :deep(svg) {
  width: 2.4rem;
  height: 2.4rem;
}

.pricing-comparison {
  max-width: 100%;
  overflow-x: auto;
  border: 1px solid var(--border-color, #dbe5ff);
  border-radius: 1.1rem;
  background: var(--surface-color, #fff);
}

.pricing-table {
  width: 100%;
  min-width: 46rem;
  border-collapse: collapse;
  color: var(--text-primary, #172554);
}

.pricing-table th,
.pricing-table td {
  padding: 0.65rem clamp(0.65rem, 1.3vw, 1.15rem);
  border-bottom: 1px solid var(--border-color, #dbe5ff);
}

.pricing-table thead th {
  width: 21%;
  padding-block: 1rem;
  background: var(--nav-hover, #eaf0ff);
  text-align: center;
}

.pricing-table .features-heading {
  width: 37%;
  text-align: left;
}

.features-heading span,
.pricing-table tbody th span {
  display: block;
  margin-top: 0.2rem;
  color: var(--text-secondary, #64748b);
  font-size: 0.8rem;
  font-weight: 400;
  line-height: 1.35;
}

.plan-name,
.plan-price,
.plan-subtitle {
  display: block;
}

.plan-name {
  font-size: 1.2rem;
  font-weight: 800;
}

.plan-price {
  margin: 0.25rem 0;
  color: var(--accent-color, #1d4ed8);
  font-size: clamp(1.2rem, 2vw, 1.75rem);
  font-weight: 800;
}

.plan-price small,
.plan-subtitle {
  font-size: 0.8rem;
  font-weight: 500;
}

.pricing-table .pro-max-heading {
  box-shadow: inset 0 3px #ffd450;
}

.pricing-table tbody th,
.action-label {
  text-align: left;
}

.pricing-table tbody td,
.pricing-table tfoot td:not(.action-label) {
  text-align: center;
}

.allowance {
  display: inline-block;
  padding: 0.35rem 0.55rem;
  border-radius: 0.55rem;
  background: var(--nav-hover, #eaf0ff);
  font-size: 0.82rem;
}

.is-included {
  background: #dcfce7;
  color: #166534;
}

.is-unavailable {
  background: transparent;
  color: var(--text-secondary, #64748b);
}

.pricing-table tfoot td {
  border-bottom: 0;
}

.action-label,
.quota-note,
.selection-message {
  color: var(--text-secondary, #64748b);
  font-size: 0.85rem;
}

.pricing-table button {
  width: 100%;
  border: 1px solid #2450db;
  border-radius: 0.65rem;
  padding: 0.6rem 0.5rem;
  background: #2450db;
  color: #fff;
  font: inherit;
  font-weight: 700;
  cursor: pointer;
  transition:
    background-color 0.2s ease,
    box-shadow 0.2s ease;
}

.pricing-table button:hover {
  background: #1d3fb8;
  box-shadow: 0 0.3rem 0.65rem rgb(30 64 175 / 20%);
}

.pricing-table .outline-button {
  background: transparent;
  color: var(--accent-color, #1d4ed8);
}

.pricing-table .outline-button:hover {
  background: var(--nav-hover, #eaf0ff);
}

.pricing-table button[aria-pressed="true"] {
  box-shadow: inset 0 0 0 2px #ffd450;
}

.pricing-table button:focus-visible,
.pricing-comparison:focus-visible {
  outline: 2px solid var(--accent-color, #1d4ed8);
  outline-offset: 3px;
}

.quota-note,
.selection-message {
  margin: 0.7rem 0 0;
  text-align: center;
}

.selection-message:empty {
  margin: 0;
}

@media (max-width: 640px) {
  .hero-icon {
    display: none;
  }
}
@media (min-width: 1024px) {
  .pricing-page {
    padding-block: 0 0.5rem;
  }

  .pricing-hero {
    margin-bottom: 0.55rem;
    padding-block: 0.55rem;
  }

  .pricing-hero h1 {
    font-size: clamp(1.65rem, 2.5vw, 2.35rem);
  }

  .hero-icon {
    width: 3.25rem;
  }

  .pricing-table th,
  .pricing-table td {
    padding-block: 0.32rem;
  }

  .pricing-table thead th {
    padding-block: 0.55rem;
  }

  .features-heading span,
  .pricing-table tbody th span {
    margin-top: 0.1rem;
    font-size: 0.75rem;
    line-height: 1.25;
  }

  .allowance {
    padding-block: 0.22rem;
  }

  .pricing-table button {
    padding-block: 0.4rem;
  }

  .quota-note,
  .selection-message {
    margin-top: 0.4rem;
  }

  .selection-message:empty {
    margin: 0;
  }
}
</style>
