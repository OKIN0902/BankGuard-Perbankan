<script setup>
import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { auth, protectedApi } from '../services/session.js'

const form = ref({
  user_id: '',
  amount: '',
  historical_average: '',
  destination_new: false,
  transfers_10min: 1,
})
const errors = ref([])
const result = ref(null)
const router = useRouter()
const instanceName = computed(() => auth.instance_name)
const busy = ref(false)
watch(form, () => { if (!busy.value) { result.value = null; errors.value = [] } }, { deep: true, flush: 'sync' })

const rupiah = (n) => 'Rp' + Number(n).toLocaleString('id-ID')

// Batas sesuai contracts.md
function validate() {
  const e = []
  const f = form.value
  const id = String(f.user_id).trim()
  if (id.length < 1 || id.length > 64) e.push('ID pengguna wajib diisi, 1–64 karakter.')
  const intIn = (v, max) => typeof v === 'number' && Number.isInteger(v) && v >= 1 && v <= max
  if (!intIn(f.amount, 1e12)) e.push('Nominal harus bilangan bulat 1 sampai 1.000.000.000.000.')
  if (!intIn(f.historical_average, 1e12)) e.push('Rata-rata historis harus bilangan bulat 1 sampai 1.000.000.000.000.')
  if (!intIn(f.transfers_10min, 1e6)) e.push('Jumlah transfer 10 menit harus bilangan bulat 1 sampai 1.000.000.')
  return e
}

async function submit() {
  if (busy.value) return
  errors.value = validate()
  result.value = null
  if (errors.value.length) return
  busy.value = true
  try {
    const body = { ...form.value, user_id: String(form.value.user_id).trim() }
    const response = await protectedApi('/api/transactions', { method: 'POST', body })
    result.value = response.transaction
  } catch (e) {
    errors.value = [e.message || 'Analisis gagal.']
    if (e.status === 401) await router.replace('/login')
  } finally { busy.value = false }
}

function reset() {
  form.value = { user_id: '', amount: '', historical_average: '', destination_new: false, transfers_10min: 1 }
  errors.value = []
  result.value = null
}

function isiContoh() {
  form.value = { user_id: 'USER-001', amount: 10000000, historical_average: 500000, destination_new: true, transfers_10min: 1 }
}
</script>

<template>
  <div class="row g-3">
    <!-- form -->
    <div class="col-12 col-lg-6">
      <div class="bg-card">
        <div class="d-flex justify-content-between align-items-center mb-3">
          <h2 class="h5 fw-bold mb-0">Transaksi fiktif</h2>
          <button type="button" class="btn btn-sm btn-light btn-pill" @click="isiContoh" :disabled="busy">Isi contoh</button>
        </div>

        <form @submit.prevent="submit" novalidate>
          <fieldset :disabled="busy">
          <div class="mb-3">
            <label for="user_id" class="form-label">ID pengguna</label>
            <input id="user_id" v-model="form.user_id" type="text" maxlength="64"
                   class="form-control" placeholder="USER-001" />
          </div>
          <div class="mb-3">
            <label for="amount" class="form-label">Nominal transfer (Rp)</label>
            <input id="amount" v-model.number="form.amount" type="number" min="1" step="1"
                   class="form-control" placeholder="10000000" />
          </div>
          <div class="mb-3">
            <label for="avg" class="form-label">Rata-rata historis (Rp)</label>
            <input id="avg" v-model.number="form.historical_average" type="number" min="1" step="1"
                   class="form-control" placeholder="500000" />
          </div>
          <div class="mb-3">
            <label for="freq" class="form-label">Jumlah transfer dalam 10 menit (termasuk sekarang)</label>
            <input id="freq" v-model.number="form.transfers_10min" type="number" min="1" step="1"
                   class="form-control" />
          </div>
          <div class="form-check form-switch mb-3">
            <input id="dest" v-model="form.destination_new" class="form-check-input" type="checkbox" role="switch" />
            <label for="dest" class="form-check-label">Rekening tujuan baru</label>
          </div>

          </fieldset>
          <div v-if="errors.length" class="alert alert-danger py-2" role="alert">
            <ul class="mb-0 ps-3">
              <li v-for="e in errors" :key="e">{{ e }}</li>
            </ul>
          </div>

          <div class="d-flex gap-2">
            <button type="submit" class="btn btn-brand flex-grow-1" :disabled="busy">{{ busy ? 'Menyimpan...' : 'Analisis & simpan transaksi' }}</button>
            <button type="button" class="btn btn-light" style="border-radius: 14px" @click="reset" :disabled="busy">Reset</button>
          </div>
        </form>
      </div>
    </div>

    <!-- hasil -->
    <div class="col-12 col-lg-6">
      <div v-if="!result" class="bg-card empty">
        <div class="fs-1">🛡️</div>
        <p class="muted mb-0">Hasil analisis akan tampil di sini setelah transaksi dikirim.</p>
      </div>

      <div v-else>
        <div class="score-card" :class="result.level">
          <div class="small opacity-75">Skor risiko</div>
          <div class="score">{{ result.score }}<span class="fs-5 opacity-75"> / 100</span></div>
          <span class="level-pill">{{ result.level }}</span>
          <div class="small opacity-75 mt-3">Dianalisis oleh {{ instanceName }}</div>
        </div>

        <div class="bg-card mt-3">
          <div class="alert alert-success py-2" role="status">Transaksi tersimpan.</div>
          <h3 class="h6 fw-bold">Alasan</h3>
          <ul v-if="result.reasons.length" class="mb-3 ps-3">
            <li v-for="r in result.reasons" :key="r">{{ r }}</li>
          </ul>
          <p v-else class="muted">Tidak ada indikator risiko yang aktif.</p>
          <div class="muted small">
            {{ result.user_id }} · {{ rupiah(result.amount) }} · rata-rata {{ rupiah(result.historical_average) }}
          </div>
          <div class="muted small mt-2">ID: {{ result.id }} · {{ new Date(result.created_at).toLocaleString('id-ID') }}</div>
          <router-link class="btn btn-outline-primary btn-sm mt-3" to="/dashboard">Lihat dashboard</router-link>
          <p class="muted small mt-3 mb-0">
            Skor adalah peringatan untuk ditinjau, bukan bukti penipuan.
          </p>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.empty { text-align: center; padding: 48px 20px; }
.score-card {
  border-radius: 24px; padding: 28px; color: #fff;
  box-shadow: 0 12px 30px rgba(31, 37, 64, 0.15);
}
.score-card.TINGGI { background: linear-gradient(145deg, #e5484d, #ff8a8e); }
.score-card.SEDANG { background: linear-gradient(145deg, #f0a500, #ffd166); }
.score-card.RENDAH { background: linear-gradient(145deg, #1f9d6b, #5fd3a3); }
.score { font-size: 4rem; font-weight: 700; line-height: 1.1; }
.level-pill {
  display: inline-block; background: rgba(255, 255, 255, 0.3);
  border-radius: 999px; padding: 4px 16px; font-weight: 700;
}
</style>