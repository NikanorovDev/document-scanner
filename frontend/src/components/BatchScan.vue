<template>
  <div class="columns is-centered">
    <div class="column is-8">
      <div class="card">
        <header class="card-header">
          <p class="card-header-title">
            <span class="icon"><i class="fas fa-file-pdf"></i></span>
            <span>Пакетное сканирование в PDF</span>
          </p>
        </header>
        <div class="card-content">
          <div class="file-upload-zone" @click="$refs.fileInput.click()">
            <div class="upload-icon">
              <i class="fas fa-images"></i>
            </div>
            <p class="upload-text">Нажмите для загрузки фото</p>
            <p class="upload-hint">
              Можно выбрать несколько файлов • Общий размер до 50 МБ
            </p>
            <input
              type="file"
              ref="fileInput"
              accept="image/*"
              multiple
              @change="handleFiles"
              hidden
            />
          </div>

          <div v-if="files.length" class="mt-4">
            <label class="label">
              <span class="icon"><i class="fas fa-check-circle"></i></span>
              <span>Выбрано файлов: {{ files.length }}</span>
            </label>
            <div class="tags mt-2">
              <span v-for="(f, i) in files" :key="i" class="tag is-primary">
                <span class="icon is-small"
                  ><i class="fas fa-file-image"></i
                ></span>
                <span>{{ f.name }}</span>
              </span>
            </div>
          </div>

          <div class="field mt-4">
            <label class="label">
              <span>Режим обработки</span>
            </label>
            <div class="control">
              <div class="select is-fullwidth">
                <select v-model="mode">
                  <option value="color">Цветной</option>
                  <option value="bw">Ч/Б документ</option>
                  <option value="enhanced">Улучшенный</option>
                </select>
              </div>
            </div>
          </div>

          <div class="buttons mt-5">
            <button
              class="button is-primary is-medium is-fullwidth"
              @click="batchScan"
              :disabled="!files.length || isLoading"
            >
              <span class="icon">
                <i
                  class="fas"
                  :class="isLoading ? 'fa-spinner fa-spin' : 'fa-cogs'"
                ></i>
              </span>
              <span>{{
                isLoading ? "Обработка..." : "Обработать и скачать PDF"
              }}</span>
            </button>
          </div>
        </div>
      </div>

      <div class="notification is-danger mt-4 fade-in" v-if="error">
        <button class="delete" @click="error = null"></button>
        <span class="icon"><i class="fas fa-exclamation-triangle"></i></span>
        <span>{{ error }}</span>
      </div>
    </div>
  </div>
</template>

<script>
import { ref } from "vue";

export default {
  setup() {
    const files = ref([]);
    const mode = ref("color");
    const isLoading = ref(false);
    const error = ref(null);

    const handleFiles = (e) => {
      const arr = Array.from(e.target.files);
      const total = arr.reduce((a, f) => a + f.size, 0);
      if (total > 50 * 1024 * 1024) {
        error.value = "Общий размер файлов превышает 50 МБ";
        return;
      }
      files.value = arr;
      error.value = null;
    };

    const batchScan = async () => {
      if (!files.value.length) return;
      isLoading.value = true;
      error.value = null;
      const fd = new FormData();
      files.value.forEach((f) => fd.append("images", f));
      fd.append("mode", mode.value);
      try {
        const res = await fetch("/api/batch_scan", {
          method: "POST",
          body: fd,
        });
        if (!res.ok) {
          const d = await res.json();
          throw new Error(d.error || "Ошибка сервера");
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "scanned_documents.pdf";
        a.click();
        URL.revokeObjectURL(url);
      } catch (e) {
        error.value = e.message;
      } finally {
        isLoading.value = false;
      }
    };

    return { files, mode, isLoading, error, handleFiles, batchScan };
  },
};
</script>
