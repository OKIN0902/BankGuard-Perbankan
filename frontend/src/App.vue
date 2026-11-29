<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const isLogin = computed(() => route.path === '/login')
const title = computed(
  () => ({ '/dashboard': 'Dashboard', '/simulator': 'Simulator Transaksi' })[route.path] || ''
)

function logout() {
  // SEMENTARA (FE-02): belum memanggil API.
  // Di FE-04 diganti dengan POST /api/logout + token CSRF.
  router.push('/login')
}
</script>

<template>
  <router-view v-if="isLogin" />

  <div v-else class="shell">
    <aside class="sidebar">
      <div class="logo">B</div>
      <router-link to="/dashboard" class="nav-item" title="Dashboard">▦</router-link>
      <router-link to="/simulator" class="nav-item" title="Simulator">⇄</router-link>
      <div class="spacer"></div>
      <button class="nav-item nav-btn" title="Logout" @click="logout">⎋</button>
    </aside>

    <main class="main">
      <header class="topbar">
        <h1 class="h4 mb-0 fw-bold">{{ title }}</h1>
        <button class="btn btn-light btn-pill" @click="logout">Logout</button>
      </header>
      <router-view />
    </main>
  </div>
</template>

<style>
:root {
  --primary: #5b6cff;
  --primary-soft: #eef0ff;
  --bg: #eef2f6;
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
  background: var(--bg);
  color: var(--ink);
  font-family: 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif;
}

/* kerangka */
.shell { display: flex; min-height: 100vh; }
.sidebar {
  width: 84px; background: #fff; display: flex; flex-direction: column;
  align-items: center; padding: 20px 0; gap: 10px;
  position: sticky; top: 0; height: 100vh;
}
.logo {
  width: 44px; height: 44px; border-radius: 14px; background: var(--primary);
  color: #fff; font-weight: 700; display: flex; align-items: center;
  justify-content: center; margin-bottom: 18px;
}
.nav-item {
  width: 48px; height: 48px; border-radius: 14px; display: flex;
  align-items: center; justify-content: center; font-size: 1.3rem;
  color: var(--muted); text-decoration: none; background: none; border: 0;
}
.nav-item.router-link-active { background: var(--primary-soft); color: var(--primary); }
.nav-item:hover { color: var(--primary); }
.spacer { flex: 1; }
.main { flex: 1; padding: 24px; min-width: 0; }
.topbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }

@media (max-width: 767px) {
  .sidebar {
    position: fixed; bottom: 0; left: 0; right: 0; top: auto; width: 100%;
    height: 64px; flex-direction: row; justify-content: space-around;
    padding: 8px; z-index: 10; box-shadow: 0 -4px 20px rgba(31, 37, 64, 0.08);
  }
  .logo, .spacer { display: none; }
  .main { padding: 16px 16px 90px; }
}

/* komponen umum */
.bg-card {
  background: #fff; border-radius: 20px; padding: 20px;
  box-shadow: 0 8px 30px rgba(91, 108, 255, 0.08);
}
.btn-pill { border-radius: 999px; padding: 6px 16px; }
.btn-brand {
  background: var(--primary); border: 0; color: #fff; border-radius: 14px;
  padding: 12px 18px; font-weight: 600;
}
.btn-brand:hover { background: #4a5bf0; color: #fff; }
.form-control {
  border-radius: 12px; background: #f5f7ff; border: 1px solid transparent; padding: 0.7rem 0.9rem;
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