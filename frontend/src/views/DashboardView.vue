<script setup>
import { ref, computed } from 'vue'

// DATA MOCK (contoh sementara, bukan hasil pengujian).
// Bentuknya mengikuti contracts.md. Di FE-04 diganti dengan GET /api/transactions.
const data = ref({
  instance_name: 'BankGuard-01',
  total: 4,
  high_count: 1,
  medium_count: 1,
  low_count: 2,
  transactions: [
    { id: '1', created_at: '2026-11-29T10:05:00Z', user_id: 'USER-001', amount: 10000000, score: 75, level: 'TINGGI', reasons: ['Rekening tujuan baru', 'Nominal tidak biasa'] },
    { id: '2', created_at: '2026-11-29T09:40:00Z', user_id: 'USER-002', amount: 2500000, score: 40, level: 'SEDANG', reasons: ['Rekening tujuan baru'] },
    { id: '3', created_at: '2026-11-29T09:10:00Z', user_id: 'USER-003', amount: 300000, score: 0, level: 'RENDAH', reasons: [] },
    { id: '4', created_at: '2026-11-29T08:55:00Z', user_id: 'USER-004', amount: 450000, score: 25, level: 'RENDAH', reasons: ['Frekuensi tinggi'] },
  ],
})

const rupiah = (n) => 'Rp' + Number(n).toLocaleString('id-ID')
const jam = (iso) =>
  new Date(iso).toLocaleString('id-ID', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })

const stats = computed(() => [
  { label: 'Total transaksi', value: data.value.total, cls: 'primary' },
  { label: 'Risiko tinggi', value: data.value.high_count, cls: 'TINGGI' },
  { label: 'Risiko sedang', value: data.value.medium_count, cls: 'SEDANG' },
  { label: 'Risiko rendah', value: data.value.low_count, cls: 'RENDAH' },
])

const persen = (n) => (data.value.total ? Math.round((n / data.value.total) * 100) : 0)
</script>

<template>
  <div>
    <div class="mb-3 d-flex align-items-center gap-2">
      <span class="muted">Server aktif:</span>
      <span class="level RENDAH">{{ data.instance_name }}</span>
    </div>

    <!-- kartu angka -->
    <div class="row g-3 mb-4">
      <div v-for="s in stats" :key="s.label" class="col-6 col-lg-3">
        <div class="bg-card stat">
          <div class="muted small">{{ s.label }}</div>
          <div class="stat-value" :class="s.cls">{{ s.value }}</div>
        </div>
      </div>
    </div>

    <div class="row g-3">
      <!-- daftar transaksi -->
      <div class="col-12 col-lg-8">
        <div class="bg-card">
          <div class="d-flex justify-content-between align-items-center mb-3">
            <h2 class="h5 fw-bold mb-0">Transaksi terbaru</h2>
            <span class="muted small">maks. 100 terbaru</span>
          </div>

          <div v-if="data.transactions.length === 0" class="text-center muted py-4">
            Belum ada transaksi. Coba kirim dari halaman Simulator.
          </div>

          <div v-for="t in data.transactions" :key="t.id" class="tx">
            <div class="tx-icon" :class="t.level">{{ t.score }}</div>
            <div class="tx-body">
              <div class="fw-semibold">{{ t.user_id }}</div>
              <div class="muted small">
                {{ t.reasons.length ? t.reasons.join(', ') : 'Tidak ada indikator risiko' }}
              </div>
              <div class="muted small">{{ jam(t.created_at) }}</div>
            </div>
            <div class="text-end">
              <div class="fw-bold">{{ rupiah(t.amount) }}</div>
              <span class="level" :class="t.level">{{ t.level }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- ringkasan kategori -->
      <div class="col-12 col-lg-4">
        <div class="bg-card">
          <h2 class="h5 fw-bold mb-3">Sebaran risiko</h2>
          <div v-for="r in [
            { k: 'TINGGI', n: data.high_count },
            { k: 'SEDANG', n: data.medium_count },
            { k: 'RENDAH', n: data.low_count },
          ]" :key="r.k" class="mb-3">
            <div class="d-flex justify-content-between small mb-1">
              <span class="fw-semibold">{{ r.k }}</span>
              <span class="muted">{{ r.n }} ({{ persen(r.n) }}%)</span>
            </div>
            <div class="bar"><div class="bar-fill" :class="r.k" :style="{ width: persen(r.n) + '%' }"></div></div>
          </div>
          <p class="muted small mb-0">
            Skor adalah peringatan untuk ditinjau, bukan bukti penipuan.
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.stat-value { font-size: 2rem; font-weight: 700; line-height: 1.2; }
.stat-value.primary { color: var(--primary); }
.stat-value.TINGGI { color: var(--high); }
.stat-value.SEDANG { color: var(--mid); }
.stat-value.RENDAH { color: var(--low); }

.tx { display: flex; align-items: center; gap: 14px; padding: 12px; border-radius: 16px; }
.tx:nth-child(even) { background: #f7f8ff; }
.tx-icon {
  width: 48px; height: 48px; border-radius: 14px; display: flex; align-items: center;
  justify-content: center; font-weight: 700; flex-shrink: 0;
}
.tx-icon.TINGGI { background: var(--high-bg); color: var(--high); }
.tx-icon.SEDANG { background: var(--mid-bg); color: var(--mid); }
.tx-icon.RENDAH { background: var(--low-bg); color: var(--low); }
.tx-body { flex: 1; min-width: 0; }

.bar { height: 10px; background: #eef0f7; border-radius: 99px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 99px; }
.bar-fill.TINGGI { background: var(--high); }
.bar-fill.SEDANG { background: #f0b429; }
.bar-fill.RENDAH { background: var(--low); }
</style>