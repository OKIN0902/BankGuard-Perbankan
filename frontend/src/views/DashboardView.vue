<script setup>
import { ref, computed } from 'vue'

// DATA MOCK (contoh sementara, bukan hasil pengujian).
// Bentuknya mengikuti contracts.md. Di FE-04 diganti dengan GET /api/transactions.
const data = ref({
  instance_name: 'BankGuard-01',
  total: 6,
  high_count: 2,
  medium_count: 1,
  low_count: 3,
  transactions: [
    { id: '1', created_at: '2026-11-29T10:05:00Z', user_id: 'USER-001', amount: 10000000, score: 75, level: 'TINGGI', reasons: ['Rekening tujuan baru', 'Nominal tidak biasa'] },
    { id: '2', created_at: '2026-11-29T09:52:00Z', user_id: 'USER-002', amount: 8000000, score: 100, level: 'TINGGI', reasons: ['Rekening tujuan baru', 'Nominal tidak biasa', 'Frekuensi tinggi'] },
    { id: '3', created_at: '2026-11-29T09:40:00Z', user_id: 'USER-003', amount: 2500000, score: 40, level: 'SEDANG', reasons: ['Rekening tujuan baru'] },
    { id: '4', created_at: '2026-11-29T09:10:00Z', user_id: 'USER-004', amount: 300000, score: 0, level: 'RENDAH', reasons: [] },
    { id: '5', created_at: '2026-11-29T08:55:00Z', user_id: 'USER-005', amount: 450000, score: 25, level: 'RENDAH', reasons: ['Frekuensi tinggi'] },
    { id: '6', created_at: '2026-11-29T08:30:00Z', user_id: 'USER-006', amount: 1800000, score: 35, level: 'RENDAH', reasons: ['Nominal tidak biasa'] },
  ],
})

const filter = ref('SEMUA')

const rupiah = (n) => 'Rp' + Number(n).toLocaleString('id-ID')
const waktu = (iso) =>
  new Date(iso).toLocaleString('id-ID', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })

const bars = computed(() => {
  const list = [
    { k: 'TINGGI', n: data.value.high_count },
    { k: 'SEDANG', n: data.value.medium_count },
    { k: 'RENDAH', n: data.value.low_count },
  ]
  const max = Math.max(1, ...list.map((x) => x.n))
  return list.map((x) => ({ ...x, h: Math.round((x.n / max) * 100) }))
})

const topScore = computed(() => Math.max(0, ...data.value.transactions.map((t) => t.score)))
const avgScore = computed(() => {
  const list = data.value.transactions
  return list.length ? Math.round(list.reduce((s, t) => s + t.score, 0) / list.length) : 0
})
const topReasons = computed(() => {
  const count = {}
  data.value.transactions.forEach((t) => t.reasons.forEach((r) => { count[r] = (count[r] || 0) + 1 }))
  return Object.entries(count).sort((a, b) => b[1] - a[1])
})
const shown = computed(() =>
  filter.value === 'SEMUA' ? data.value.transactions : data.value.transactions.filter((t) => t.level === filter.value)
)
</script>

<template>
  <div>
    <!-- kartu angka -->
    <div class="row g-3 mb-3">
      <div class="col-6 col-lg-3">
        <div class="stat stat-main">
          <div class="small opacity-75">Total transaksi</div>
          <div class="stat-value">{{ data.total }}</div>
          <div class="small opacity-75">Server: {{ data.instance_name }}</div>
        </div>
      </div>
      <div class="col-6 col-lg-3">
        <div class="bg-card stat">
          <div class="muted small">Risiko tinggi</div>
          <div class="stat-value text-high">{{ data.high_count }}</div>
          <div class="muted small">perlu ditinjau</div>
        </div>
      </div>
      <div class="col-6 col-lg-3">
        <div class="bg-card stat">
          <div class="muted small">Risiko sedang</div>
          <div class="stat-value text-mid">{{ data.medium_count }}</div>
          <div class="muted small">pantau</div>
        </div>
      </div>
      <div class="col-6 col-lg-3">
        <div class="bg-card stat">
          <div class="muted small">Risiko rendah</div>
          <div class="stat-value text-low">{{ data.low_count }}</div>
          <div class="muted small">wajar</div>
        </div>
      </div>
    </div>

    <div class="row g-3 mb-3">
      <!-- grafik batang -->
      <div class="col-12 col-lg-7">
        <div class="bg-card h-100">
          <h2 class="h6 fw-bold mb-3">Sebaran kategori risiko</h2>
          <div class="chart">
            <div v-for="b in bars" :key="b.k" class="chart-col">
              <div class="chart-num">{{ b.n }}</div>
              <div class="chart-track">
                <div class="chart-bar" :class="b.k" :style="{ height: Math.max(b.h, 6) + '%' }"></div>
              </div>
              <div class="chart-label">{{ b.k }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- ringkasan -->
      <div class="col-12 col-lg-5">
        <div class="bg-card h-100">
          <h2 class="h6 fw-bold mb-3">Ringkasan skor</h2>
          <div class="d-flex gap-3 mb-3">
            <div class="mini">
              <div class="muted small">Skor tertinggi</div>
              <div class="mini-value">{{ topScore }}</div>
            </div>
            <div class="mini">
              <div class="muted small">Rata-rata skor</div>
              <div class="mini-value">{{ avgScore }}</div>
            </div>
          </div>
          <div class="muted small mb-2">Alasan paling sering</div>
          <div v-if="topReasons.length === 0" class="muted small">Belum ada alasan tercatat.</div>
          <div v-for="r in topReasons" :key="r[0]" class="d-flex justify-content-between small py-1 reason">
            <span>{{ r[0] }}</span>
            <span class="fw-bold">{{ r[1] }}x</span>
          </div>
        </div>
      </div>
    </div>

    <!-- daftar transaksi -->
    <div class="bg-card">
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <h2 class="h6 fw-bold mb-0">Transaksi terbaru</h2>
          <span class="muted small">Maksimal 100 transaksi terbaru</span>
        </div>
        <select v-model="filter" class="form-select form-select-sm filter" aria-label="Filter kategori">
          <option value="SEMUA">Semua kategori</option>
          <option value="TINGGI">Tinggi</option>
          <option value="SEDANG">Sedang</option>
          <option value="RENDAH">Rendah</option>
        </select>
      </div>

      <div v-if="shown.length === 0" class="text-center muted py-4">
        Tidak ada transaksi pada kategori ini.
      </div>

      <div v-for="t in shown" :key="t.id" class="tx">
        <div class="tx-score" :class="t.level">{{ t.score }}</div>
        <div class="tx-body">
          <div class="fw-semibold">{{ t.user_id }}</div>
          <div class="muted small">
            {{ t.reasons.length ? t.reasons.join(', ') : 'Tidak ada indikator risiko' }}
          </div>
        </div>
        <div class="tx-time muted small">{{ waktu(t.created_at) }}</div>
        <div class="tx-end">
          <div class="fw-bold">{{ rupiah(t.amount) }}</div>
          <span class="level" :class="t.level">{{ t.level }}</span>
        </div>
      </div>

      <p class="muted small mt-3 mb-0">Skor adalah peringatan untuk ditinjau, bukan bukti penipuan.</p>
    </div>
  </div>
</template>

<style scoped>
.stat { padding: 18px; border-radius: 20px; height: 100%; }
.bg-card.stat { box-shadow: 0 8px 30px rgba(91, 108, 255, 0.08); }
.stat-main {
  color: #fff;
  background: linear-gradient(145deg, #5b6cff, #8f7bff);
  box-shadow: 0 12px 30px rgba(91, 108, 255, 0.35);
}
.stat-value { font-size: 2.2rem; font-weight: 800; line-height: 1.15; }
.text-high { color: var(--high); }
.text-mid { color: var(--mid); }
.text-low { color: var(--low); }

.chart { display: flex; align-items: flex-end; justify-content: space-around; gap: 16px; height: 220px; }
.chart-col { flex: 1; max-width: 110px; height: 100%; display: flex; flex-direction: column; align-items: center; }
.chart-num { font-weight: 700; margin-bottom: 6px; }
.chart-track { flex: 1; width: 100%; display: flex; align-items: flex-end; }
.chart-bar { width: 100%; border-radius: 8px 8px 0 0; min-height: 12px; }
.chart-bar.TINGGI { background: linear-gradient(180deg, #ff8a8e, #e5484d); }
.chart-bar.SEDANG { background: linear-gradient(180deg, #ffd166, #f0a500); }
.chart-bar.RENDAH { background: linear-gradient(180deg, #5fd3a3, #1f9d6b); }
.chart-label { margin-top: 8px; font-size: 0.75rem; font-weight: 700; color: var(--muted); }

.mini { flex: 1; background: var(--primary-soft); border-radius: 16px; padding: 12px 14px; }
.mini-value { font-size: 1.8rem; font-weight: 800; color: var(--primary); line-height: 1.2; }
.reason { border-bottom: 1px dashed #e4e7f5; }
.reason:last-child { border-bottom: 0; }

.filter { width: auto; border-radius: 999px; background-color: #f5f7ff; border-color: transparent; }

.tx {
  display: flex; align-items: center; gap: 14px; padding: 12px;
  border-radius: 16px; background: #f7f8ff; margin-bottom: 8px;
}
.tx-score {
  width: 46px; height: 46px; border-radius: 14px; display: flex; align-items: center;
  justify-content: center; font-weight: 800; flex-shrink: 0;
}
.tx-score.TINGGI { background: var(--high-bg); color: var(--high); }
.tx-score.SEDANG { background: var(--mid-bg); color: var(--mid); }
.tx-score.RENDAH { background: var(--low-bg); color: var(--low); }
.tx-body { flex: 1; min-width: 0; }
.tx-end { text-align: right; min-width: 120px; }

@media (max-width: 767px) {
  .tx { flex-wrap: wrap; }
  .tx-time { order: 4; width: 100%; padding-left: 60px; }
  .chart { height: 180px; }
}
</style>