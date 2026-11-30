<script setup>
import { computed, ref } from 'vue'
import { auth, signOut } from './services/session.js'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const isLogin = computed(() => route.path === '/login')
const title = computed(
  () => ({ '/dashboard': 'Dashboard', '/simulator': 'Simulator Transaksi' })[route.path] || ''
)

const logoutBusy = ref(false)
const logoutError = ref('')
async function logout() {
  if (logoutBusy.value) return
  logoutBusy.value = true
  logoutError.value = ''
  try {
    await signOut()
    await router.replace('/login')
  } catch (e) {
    logoutError.value = e.message
  } finally {
    logoutBusy.value = false
  }
}
</script>

<template>
  <router-view v-if="isLogin" />

  <div v-else class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="logo">B</div>
        <span class="brand-name">BankGuard</span>
      </div>

      <router-link to="/dashboard" class="nav-item">
        <span class="nav-ico">▦</span><span class="nav-text">Dashboard</span>
      </router-link>
      <router-link to="/simulator" class="nav-item">
        <span class="nav-ico">⇄</span><span class="nav-text">Simulator</span>
      </router-link>

      <div class="spacer"></div>

      <button type="button" class="nav-item nav-btn" @click="logout" :disabled="logoutBusy">
        <span class="nav-ico">⎋</span><span class="nav-text">Logout</span>
      </button>
    </aside>

    <main class="main">
      <header class="topbar">
        <h1 class="h4 mb-0 fw-bold">{{ title }}</h1>
        <div class="user-chip">
          <span class="avatar">P</span>
          <span class="user-name">{{ auth.username || 'Petugas' }} · {{ auth.instance_name }}</span>
        </div>
      </header>
      <div v-if="logoutError" class="alert alert-danger" role="alert">{{ logoutError }}</div>
      <router-view />
    </main>
  </div>
</template>

<style>
:root {
  --primary: #5b6cff;
  --primary-soft: #eef0ff;
  --side-a: #4a58d8;
  --side-b: #6257e0;
  --panel: #f6f7fd;
  --ink: #1f2540;
  --muted: #8a91a8;
  --high: #e5484d;
  --high-bg: #ffecec;
  --mid: #b7791f;
  --mid-bg: #fff4d6;
  --low: #1f9d6b;
  --low-bg: #e3f7ee;
}
body {
  background: var(--panel);
  color: var(--ink);
  font-family: 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif;
}

/* kerangka */
.shell { display: flex; min-height: 100vh; }
.sidebar {
  width: 220px;
  flex-shrink: 0;
  padding: 24px 0 24px 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  position: sticky;
  top: 0;
  height: 100vh;
  background: linear-gradient(180deg, var(--side-a) 0%, var(--side-b) 100%);
}
.brand { display: flex; align-items: center; gap: 10px; padding: 0 16px 22px 8px; color: #fff; }
.logo {
  width: 38px; height: 38px; border-radius: 10px; background: rgba(255, 255, 255, 0.22);
  display: flex; align-items: center; justify-content: center; font-weight: 800;
}
.brand-name { font-size: 1.25rem; font-weight: 800; }
.nav-item {
  display: flex; align-items: center; gap: 12px; padding: 12px 18px;
  color: rgba(255, 255, 255, 0.85); text-decoration: none; background: none; border: 0;
  border-radius: 999px 0 0 999px; font-weight: 600; width: 100%; text-align: left;
}
.nav-item:hover { color: #fff; background: rgba(255, 255, 255, 0.12); }
.nav-item.router-link-active { background: var(--panel); color: var(--primary); }
.nav-ico { font-size: 1.15rem; width: 22px; text-align: center; }
.spacer { flex: 1; }

.main {
  flex: 1;
  min-width: 0;
  padding: 24px 28px;
  background: var(--panel);
}
.topbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.user-chip {
  display: flex; align-items: center; gap: 8px; background: #fff;
  padding: 5px 14px 5px 5px; border-radius: 999px; box-shadow: 0 2px 10px rgba(91, 108, 255, 0.08);
}
.avatar {
  width: 30px; height: 30px; border-radius: 50%; background: var(--primary); color: #fff;
  display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 0.85rem;
}
.user-name { font-size: 0.85rem; font-weight: 600; }

@media (max-width: 767px) {
  .shell { flex-direction: column; }
  .sidebar {
    position: fixed; left: 0; right: 0; bottom: 0; top: auto; width: 100%; height: auto; z-index: 10;
    flex-direction: row; justify-content: space-around; padding: 8px; gap: 4px;
    background: linear-gradient(90deg, var(--side-a), var(--side-b));
    box-shadow: 0 -4px 20px rgba(31, 37, 64, 0.15);
  }
  .brand, .spacer { display: none; }
  .nav-item { flex-direction: column; gap: 2px; padding: 6px 4px; border-radius: 12px; justify-content: center; text-align: center; }
  .nav-text { font-size: 0.7rem; }
  .nav-item.router-link-active { background: rgba(255, 255, 255, 0.95); }
  .main { padding: 16px 14px 90px; }
  .topbar { flex-wrap: wrap; gap: 8px; }
  .user-name { overflow-wrap: anywhere; }
}

/* komponen umum (dipakai halaman lain) */
.bg-card {
  background: #fff; border-radius: 16px; padding: 20px;
  box-shadow: 0 4px 20px rgba(91, 108, 255, 0.07);
}
.btn-pill { border-radius: 999px; padding: 6px 16px; }
.btn-brand {
  background: var(--primary); border: 0; color: #fff; border-radius: 12px;
  padding: 12px 18px; font-weight: 600;
}
.btn-brand:hover { background: #4a5bf0; color: #fff; }
.form-control {
  border-radius: 10px; background: #f5f7ff; border: 1px solid transparent; padding: 0.7rem 0.9rem;
}
.form-control:focus {
  background: #fff; border-color: var(--primary); box-shadow: 0 0 0 3px rgba(91, 108, 255, 0.15);
}
.form-label { font-size: 0.85rem; color: var(--muted); font-weight: 600; }
.muted { color: var(--muted); }

/* lencana level risiko */
.level { border-radius: 999px; padding: 3px 12px; font-size: 0.75rem; font-weight: 700; }
.level.TINGGI { background: var(--high-bg); color: var(--high); }
.level.SEDANG { background: var(--mid-bg); color: var(--mid); }
.level.RENDAH { background: var(--low-bg); color: var(--low); }
</style>