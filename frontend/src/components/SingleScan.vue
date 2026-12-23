<template>
  <div class="columns is-variable is-6">
    <div class="column is-6">
      <div class="card">
        <header class="card-header">
          <p class="card-header-title">
            <span class="icon"><i class="fas fa-camera"></i></span>
            <span>Оригинал</span>
          </p>
          <span v-if="image" class="badge is-primary ml-2">Загружено</span>
        </header>
        <div class="card-content">
          <div
            v-if="!image"
            class="file-upload-zone"
            @click="$refs.fileInput.click()"
          >
            <div class="upload-icon">
              <i class="fas fa-cloud-upload-alt"></i>
            </div>
            <p class="upload-text">Нажмите для загрузки фото</p>
            <p class="upload-hint">PNG, JPG до 10 МБ</p>
            <input
              type="file"
              ref="fileInput"
              accept="image/*"
              @change="handleFile"
              hidden
            />
          </div>

          <div v-else class="canvas-container" ref="container">
            <canvas
              ref="canvas"
              @mousedown="startDrag"
              @mousemove="drag"
              @mouseup="endDrag"
              @mouseleave="endDrag"
            ></canvas>
            <div v-if="isLoading" class="loader-overlay">
              <div class="has-text-centered">
                <span class="icon is-large">
                  <i class="fas fa-spinner fa-spin fa-3x"></i>
                </span>
                <p class="mt-3 has-text-weight-semibold">Обработка...</p>
              </div>
            </div>
          </div>

          <div class="buttons mt-4" v-if="image">
            <button
              class="button is-primary"
              @click="detect"
              :disabled="isLoading"
            >
              <span class="icon"><i class="fas fa-search"></i></span>
              <span>Найти границы</span>
            </button>
            <button class="button is-light" @click="reset">
              <span class="icon"><i class="fas fa-redo"></i></span>
              <span>Сбросить</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <div class="column is-6">
      <div class="card">
        <header class="card-header">
          <p class="card-header-title">
            <span class="icon"><i class="fas fa-file-image"></i></span>
            <span>Результат</span>
          </p>
          <span v-if="resultUrl" class="badge is-success ml-2">Готово</span>
        </header>
        <div class="card-content">
          <div class="field">
            <label class="label">
              <span>Режим обработки</span>
            </label>
            <div class="control">
              <div class="select is-fullwidth">
                <select v-model="mode" @change="autoScan">
                  <option value="color">Цветной</option>
                  <option value="bw">Ч/Б документ</option>
                  <option value="enhanced">Улучшенный</option>
                </select>
              </div>
            </div>
          </div>

          <div class="buttons mt-4">
            <button
              class="button is-info"
              @click="scan"
              :disabled="!points || isLoading"
            >
              <span class="icon"><i class="fas fa-crop-alt"></i></span>
              <span>Выправить</span>
            </button>
            <button
              class="button is-success"
              @click="download"
              :disabled="!resultUrl"
            >
              <span class="icon"><i class="fas fa-download"></i></span>
              <span>Скачать PNG</span>
            </button>
          </div>

          <div v-if="resultUrl" class="mt-4">
            <img :src="resultUrl" class="result-image" alt="Результат" />
          </div>
          <div v-else class="empty-state">
            <span class="icon is-large">
              <i class="fas fa-image fa-3x"></i>
            </span>
            <p class="mt-3 has-text-weight-semibold">
              Здесь появится результат
            </p>
            <p class="is-size-7">Нажмите «Выправить» для обработки</p>
          </div>
        </div>
      </div>
    </div>
  </div>

  <div class="notification is-danger mt-4 fade-in" v-if="error">
    <button class="delete" @click="error = null"></button>
    <span class="icon"><i class="fas fa-exclamation-triangle"></i></span>
    <span>{{ error }}</span>
  </div>
</template>

<script>
import { ref, watch, onMounted, onUnmounted, nextTick } from "vue";

export default {
  setup() {
    const image = ref(null);
    const file = ref(null);
    const points = ref(null);
    const mode = ref("color");
    const isLoading = ref(false);
    const error = ref(null);
    const resultUrl = ref(null);
    const canvas = ref(null);
    const container = ref(null);
    const scale = ref(1);
    let isDragging = false;
    let dragIndex = -1;

    const draw = () => {
      if (!canvas.value || !image.value) return;
      const ctx = canvas.value.getContext("2d");
      const img = image.value;
      const maxW = container.value.clientWidth;

      scale.value = Math.min(1, maxW / img.width);
      canvas.value.width = img.width * scale.value;
      canvas.value.height = img.height * scale.value;

      ctx.clearRect(0, 0, canvas.value.width, canvas.value.height);
      ctx.drawImage(img, 0, 0, canvas.value.width, canvas.value.height);

      if (points.value) {
        ctx.beginPath();
        ctx.moveTo(
          points.value[0][0] * scale.value,
          points.value[0][1] * scale.value,
        );
        for (let i = 1; i < 4; i++) {
          ctx.lineTo(
            points.value[i][0] * scale.value,
            points.value[i][1] * scale.value,
          );
        }
        ctx.closePath();
        ctx.strokeStyle = "#6366F1";
        ctx.lineWidth = 3;
        ctx.stroke();
        ctx.fillStyle = "rgba(99, 102, 241, 0.15)";
        ctx.fill();

        points.value.forEach((pt, idx) => {
          ctx.beginPath();
          ctx.arc(pt[0] * scale.value, pt[1] * scale.value, 8, 0, 2 * Math.PI);
          ctx.fillStyle = idx === dragIndex ? "#F59E0B" : "#EF4444";
          ctx.fill();
          ctx.strokeStyle = "white";
          ctx.lineWidth = 2;
          ctx.stroke();
        });
      }
    };

    const scheduleDraw = () => {
      nextTick(() => {
        requestAnimationFrame(draw);
      });
    };

    const getPos = (e) => {
      const rect = canvas.value.getBoundingClientRect();
      return {
        x: (e.clientX - rect.left) / scale.value,
        y: (e.clientY - rect.top) / scale.value,
      };
    };

    const startDrag = (e) => {
      if (!points.value) return;
      const pos = getPos(e);
      const threshold = 20 / scale.value;
      for (let i = 0; i < 4; i++) {
        const dx = pos.x - points.value[i][0];
        const dy = pos.y - points.value[i][1];
        if (Math.sqrt(dx * dx + dy * dy) < threshold) {
          isDragging = true;
          dragIndex = i;
          canvas.value.classList.add("is-dragging");
          break;
        }
      }
    };

    const drag = (e) => {
      if (!isDragging) return;
      const pos = getPos(e);
      points.value = points.value.map((p, i) =>
        i === dragIndex ? [pos.x, pos.y] : p,
      );
      draw();
    };

    const endDrag = () => {
      isDragging = false;
      dragIndex = -1;
      canvas.value?.classList.remove("is-dragging");
    };

    const handleFile = (e) => {
      const f = e.target.files[0];
      if (!f) return;
      if (f.size > 10 * 1024 * 1024) {
        error.value = "Файл слишком большой (макс. 10 МБ)";
        return;
      }
      error.value = null;
      resultUrl.value = null;
      points.value = null;
      file.value = f;
      const reader = new FileReader();
      reader.onload = (ev) => {
        const img = new Image();
        img.onload = () => {
          image.value = img;
          scheduleDraw();
        };
        img.src = ev.target.result;
      };
      reader.readAsDataURL(f);
    };

    const detect = async () => {
      if (!file.value) return;
      isLoading.value = true;
      error.value = null;
      const fd = new FormData();
      fd.append("image", file.value);
      try {
        const res = await fetch("/api/detect", { method: "POST", body: fd });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Ошибка сервера");
        points.value = data.points;
        scheduleDraw();
      } catch (e) {
        error.value = e.message;
      } finally {
        isLoading.value = false;
      }
    };

    const scan = async () => {
      if (!file.value || !points.value) return;
      isLoading.value = true;
      error.value = null;
      const fd = new FormData();
      fd.append("image", file.value);
      fd.append("points", JSON.stringify(points.value));
      fd.append("mode", mode.value);
      try {
        const res = await fetch("/api/scan", { method: "POST", body: fd });
        if (!res.ok) {
          const d = await res.json();
          throw new Error(d.error || "Ошибка сервера");
        }
        const blob = await res.blob();
        if (resultUrl.value) URL.revokeObjectURL(resultUrl.value);
        resultUrl.value = URL.createObjectURL(blob);
      } catch (e) {
        error.value = e.message;
      } finally {
        isLoading.value = false;
      }
    };

    const autoScan = () => {
      if (file.value && points.value && !isLoading.value) {
        scan();
      }
    };

    const download = () => {
      if (!resultUrl.value) return;
      const a = document.createElement("a");
      a.href = resultUrl.value;
      a.download = "scanned_document.png";
      a.click();
    };

    const reset = () => {
      if (resultUrl.value) URL.revokeObjectURL(resultUrl.value);
      image.value = null;
      file.value = null;
      points.value = null;
      resultUrl.value = null;
      error.value = null;
    };

    watch(points, scheduleDraw, { deep: true });

    onMounted(() => {
      window.addEventListener("resize", scheduleDraw);
    });

    onUnmounted(() => {
      window.removeEventListener("resize", scheduleDraw);
      if (resultUrl.value) URL.revokeObjectURL(resultUrl.value);
    });

    return {
      image,
      points,
      mode,
      isLoading,
      error,
      resultUrl,
      canvas,
      container,
      handleFile,
      detect,
      scan,
      autoScan,
      download,
      reset,
      startDrag,
      drag,
      endDrag,
    };
  },
};
</script>
