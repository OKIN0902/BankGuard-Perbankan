<script setup>
import { ref } from 'vue'
import { signIn, auth } from '../services/session.js'
import { useRouter } from 'vue-router'

const router = useRouter()
const username = ref('')
const password = ref('')
const error = ref('')
const showPassword = ref(false)
const busy = ref(false)

async function submit() {
  if (busy.value) return
  error.value = ''
  if (!username.value.trim() || !password.value) {
    error.value = 'Username dan password wajib diisi.'
    return
  }
  busy.value = true
  try {
    await signIn(username.value.trim(), password.value)
    password.value = ''
    await router.replace('/dashboard')
  } catch (e) {
    error.value = e.message || 'Gagal masuk. Coba lagi.'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card">
      <!-- panel kiri -->
      <div class="login-side">
        <div class="glass">
          <div class="brand-mark">B</div>
          <h2 class="headline">
            Pantau transaksi<br />
            tidak wajar<br />
            <span>lebih cepat.</span>
          </h2>
          <p class="sub">
            Skor risiko dan alasan yang mudah dibaca membantu petugas meninjau transaksi mencurigakan.
          </p>
        </div>
        <div class="orb orb-1"></div>
        <div class="orb orb-2"></div>
      </div>

      <!-- panel kanan -->
      <form class="login-form" @submit.prevent="submit" novalidate>
        <div class="brand-mark brand-mark-sm">B</div>

        <h1 class="greet">Selamat datang</h1>
        <p class="hint">Masuk sebagai petugas untuk membuka dashboard BankGuard.</p>

        <div class="mb-3">
          <label for="username" class="form-label">Username</label>
          <input
            id="username"
            v-model="username"
            type="text"
            class="form-control"
            autocomplete="username"
            placeholder="Masukkan username"
          />
        </div>

        <div class="mb-3">
          <label for="password" class="form-label">Password</label>
          <div class="pw-wrap">
            <input
              id="password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              class="form-control"
              autocomplete="current-password"
              placeholder="Masukkan password"
            />
            <button type="button" class="pw-toggle" @click="showPassword = !showPassword">
              {{ showPassword ? 'Sembunyikan' : 'Tampilkan' }}
            </button>
          </div>
        </div>

        <div v-if="error" class="alert alert-danger py-2" role="alert">{{ error }}</div>

        <div v-if="auth.error && !error" class="alert alert-warning py-2" role="alert">{{ auth.error }}</div>
        <button type="submit" class="btn-login" :disabled="busy">{{ busy ? 'Memproses...' : 'Masuk' }}</button>

        <p class="demo-note">
          Aplikasi demo. Semua data transaksi bersifat fiktif. {{ auth.instance_name }}
        </p>
      </form>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
}
.login-card {
  display: flex;
  width: 100%;
  max-width: 940px;
  min-height: 540px;
  background: #fff;
  border-radius: 28px;
  overflow: hidden;
  box-shadow: 0 24px 70px rgba(91, 108, 255, 0.18);
}

/* panel kiri */
.login-side {
  position: relative;
  flex: 1.1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 36px;
  overflow: hidden;
  background: linear-gradient(145deg, #bcd4ff 0%, #9aa8ff 45%, #d3b8ff 100%);
}
.glass {
  position: relative;
  z-index: 2;
  width: 100%;
  max-width: 340px;
  padding: 30px 28px;
  border-radius: 22px;
  color: #1f2540;
  background: rgba(255, 255, 255, 0.22);
  border: 1px solid rgba(255, 255, 255, 0.45);
  backdrop-filter: blur(10px);
}
.headline {
  font-size: 1.85rem;
  font-weight: 800;
  line-height: 1.2;
  margin: 18px 0 12px;
}
.headline span { color: #1f2540; }
.sub { margin: 0; font-size: 0.9rem; opacity: 0.9; }
.orb { position: absolute; border-radius: 50%; filter: blur(2px); }
.orb-1 { width: 220px; height: 220px; right: -60px; top: -60px; background: rgba(91, 108, 255, 0.35); }
.orb-2 { width: 260px; height: 260px; left: -90px; bottom: -100px; background: rgba(255, 255, 255, 0.35); }

.brand-mark {
  width: 46px;
  height: 46px;
  border-radius: 14px;
  background: var(--primary);
  color: #fff;
  font-weight: 800;
  font-size: 1.3rem;
  display: flex;
  align-items: center;
  justify-content: center;
}
.glass .brand-mark { background: rgba(255, 255, 255, 0.3); }
.brand-mark-sm { margin-bottom: 26px; }

/* panel kanan */
.login-form {
  flex: 1;
  padding: 48px 44px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.greet { font-size: 1.7rem; font-weight: 800; margin: 0 0 6px; color: var(--ink); }
.hint { color: var(--muted); font-size: 0.9rem; margin-bottom: 26px; }

.login-form :deep(.form-control)::placeholder { color: #b4bad0; }

.pw-wrap { position: relative; }
.pw-wrap .form-control { padding-right: 110px; }
.pw-toggle {
  position: absolute;
  right: 10px;
  top: 50%;
  transform: translateY(-50%);
  border: 0;
  background: none;
  color: var(--primary);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-login {
  margin-top: 8px;
  width: 100%;
  border: 0;
  border-radius: 14px;
  padding: 13px 18px;
  color: #fff;
  font-weight: 700;
  background: linear-gradient(90deg, #5b9dff, #7a6bff);
  box-shadow: 0 10px 24px rgba(91, 108, 255, 0.3);
  transition: transform 0.15s, box-shadow 0.15s;
}
.btn-login:hover { transform: translateY(-1px); box-shadow: 0 14px 28px rgba(91, 108, 255, 0.38); }
.demo-note { margin: 22px 0 0; text-align: center; font-size: 0.78rem; color: var(--muted); }

/* HP */
@media (max-width: 767px) {
  .login-card { flex-direction: column; min-height: 0; }
  .login-side { padding: 24px; flex: none; }
  .headline { font-size: 1.4rem; }
  .login-form { padding: 28px 24px 32px; }
  .brand-mark-sm { display: none; }
}
</style>