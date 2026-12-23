<template>
  <div>
    <section class="hero is-primary is-medium">
      <div class="hero-body">
        <div class="container has-text-centered">
          <h1 class="title">
            <span class="icon is-large mr-3">
              <i class="fas fa-file-alt"></i>
            </span>
            Document Scanner
          </h1>
          <p class="subtitle mt-3">
            Превратите фото документа в ровный отсканированный лист
          </p>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="tabs is-centered is-medium">
          <ul>
            <li :class="{ 'is-active': mode === 'single' }">
              <a @click="mode = 'single'">
                <span class="icon"><i class="fas fa-image"></i></span>
                <span>Одиночное сканирование</span>
              </a>
            </li>
            <li :class="{ 'is-active': mode === 'batch' }">
              <a @click="mode = 'batch'">
                <span class="icon"><i class="fas fa-file-pdf"></i></span>
                <span>Пакетное в PDF</span>
              </a>
            </li>
          </ul>
        </div>

        <div class="fade-in" :key="mode">
          <SingleScan v-if="mode === 'single'" />
          <BatchScan v-if="mode === 'batch'" />
        </div>
      </div>
    </section>

    <footer class="footer">
      <div class="content has-text-centered">
        <p><strong>Document Scanner</strong></p>
      </div>
    </footer>
  </div>
</template>

<script>
import { ref } from "vue";
import SingleScan from "./components/SingleScan.vue";
import BatchScan from "./components/BatchScan.vue";

export default {
  components: { SingleScan, BatchScan },
  setup() {
    const mode = ref("single");
    return { mode };
  },
};
</script>
