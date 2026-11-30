# Integrasi ketua — BankGuard
Basis: main 98277c383da45f5812d12b4a131d2f5710e051ea. PR #10–13 telah digabungkan; desain Amelia, scoring dan API Faiz, serta SQLite Ibra dipertahankan. Integrasi ini mengganti data mock dengan API sebenarnya, menambah pembacaan transaksi berdasarkan ID dan menghapus tes lama yang tidak kompatibel.

## Uji lokal Windows (PowerShell dari root repo)
```powershell
git fetch origin
git switch integration/leader
git pull --ff-only origin integration/leader
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m backend.local_demo
```
Pilih password demo lokal minimal 8 karakter. Username petugas. Pada terminal kedua:
```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```
Buka http://127.0.0.1:5173. Login salah harus ditolak; login benar; isi contoh simulator (75 TINGGI), lihat dashboard; logout; reload dashboard harus meminta login. Restart backend (password boleh ditetapkan ulang), login kembali dan periksa persistensi. Uji juga skor 0, 40, 100 dan validasi input. Untuk build gunakan npm.cmd run build.

## Handoff infrastruktur
Haris: gunakan commit integrasi yang lulus CI, bangun frontend dengan npm ci dan npm run build; salin repo dan dist yang berasal dari commit sama ke VM. Ikuti infrastructure/deployment.md untuk setup, service dan environment. Gunakan secret unik dan password demo, hostname bankguard-template, kemudian uji aplikasi melalui Nginx port 80.
Arfan: setelah template disiapkan dan dimatikan, full clone tiga VM dengan identitas/secret masing-masing, tanpa menginstal ulang OS; ikuti infrastructure/cloning.md. Script clone.ps1 di main masih TODO, gunakan full clone VirtualBox manual atau implementasi Arfan. Jangan klaim sudah cloning tanpa bukti.
Guntur: ikuti infrastructure/network.md untuk NAT 8081–8083 ke port 80 dan akses dari perangkat lain; bind ke IP LAN tertentu, firewall Private dan subnet tepercaya. Jangan buka port 8000/router ke internet.
Referensi implementasi infrastruktur yang pernah dibuat terpisah: branch prototype/full-implementation. Integrasi FE/BE/DB ini tidak menimpa pekerjaan infrastruktur anggota.

## Bukti
GitHub Actions Integration checks menjalankan Python 3.12 dan build npm ci. Status aktual lihat Actions. Uji browser manual, deployment Nginx/Gunicorn pada Ubuntu, cloning dan akses perangkat lain tetap harus dibuktikan secara nyata.
