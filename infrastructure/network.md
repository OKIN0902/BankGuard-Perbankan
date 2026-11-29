# Rencana jaringan

Status: **rencana JR-01 siap; penerapan dan pengujian belum dilakukan**. Branch `infra/network`, Issue #8. Sebelum aturan diterapkan pada JR-02, pastikan IN-03 (Nginx dan Gunicorn dari Haris) serta VM BankGuard dari Arfan sudah tersedia.

## Prinsip alur

Browser → Nginx VM port 80 → file Vue `frontend/dist` atau `/api` → Gunicorn `127.0.0.1:8000` → SQLite lokal VM. Port 8000 hanya loopback, tidak dibuka ke LAN dan tidak dibuatkan aturan NAT. Tidak perlu Vite atau Node.js berjalan di dalam VM. Port 80 host tidak dipakai karena dapat bentrok dengan layanan lain; yang dipetakan adalah port 80 guest.

Alamat IP LAN pada dokumen ini adalah contoh saat penyusunan. Periksa lagi dengan `ipconfig` pada laptop host sebelum demo.

## Pemetaan port

| VM | Host port | Guest port | Uji dari laptop host | Uji dari perangkat lain | Instance `/api/health` |
|---|---:|---:|---|---|---|
| BankGuard-01 | 8081 | 80 | `http://127.0.0.1:8081/` | `http://192.168.10.187:8081/` | `BankGuard-01` |
| BankGuard-02 | 8082 | 80 | `http://127.0.0.1:8082/` | `http://192.168.10.187:8082/` | `BankGuard-02` |
| BankGuard-03 | 8083 | 80 | `http://127.0.0.1:8083/` | `http://192.168.10.187:8083/` | `BankGuard-03` |

Health check memakai origin yang sama dengan halaman, misalnya `http://127.0.0.1:8081/api/health`. Respons sukses: `{"status":"ok","instance":"BankGuard-01"}`. Status 503 berarti database belum siap, bukan berarti jaringan salah.

## Perintah NAT VirtualBox

Jalankan dari PowerShell pada laptop host. `VBoxManage` tidak ada di PATH, jadi memakai path lengkap.

Tahap uji host, bind hanya ke `127.0.0.1`:

```powershell
$VB = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
& $VB modifyvm 'BankGuard-01' --nic1 nat --natpf1 'http,tcp,127.0.0.1,8081,,80'
& $VB modifyvm 'BankGuard-02' --nic1 nat --natpf1 'http,tcp,127.0.0.1,8082,,80'
& $VB modifyvm 'BankGuard-03' --nic1 nat --natpf1 'http,tcp,127.0.0.1,8083,,80'
```

Setelah uji host lulus, ganti bind supaya perangkat lain bisa masuk. Aturan lama dihapus lebih dulu karena nama aturan `http` tidak boleh dobel:

```powershell
& $VB modifyvm 'BankGuard-01' --natpf1 delete http
& $VB modifyvm 'BankGuard-01' --natpf1 'http,tcp,,8081,,80'
& $VB modifyvm 'BankGuard-02' --natpf1 delete http
& $VB modifyvm 'BankGuard-02' --natpf1 'http,tcp,,8082,,80'
& $VB modifyvm 'BankGuard-03' --natpf1 delete http
& $VB modifyvm 'BankGuard-03' --natpf1 'http,tcp,,8083,,80'
```

Kosongnya kolom host IP berarti aturan mendengar pada semua interface host. Jika ingin lebih sempit, isi dengan IP LAN host yang sudah diverifikasi.

Cek aturan yang terbentuk:

```powershell
& $VB showvminfo 'BankGuard-01' --machinereadable | Select-String natpf
```

## Firewall host

Jalankan sebagai Administrator. Izinkan hanya TCP 8081–8083 dari subnet LAN yang dipakai; sesuaikan subnet bila IP berubah:

```powershell
New-NetFirewallRule -DisplayName 'BankGuard 8081-8083 (LAN)' -Direction Inbound -Protocol TCP -LocalPort 8081,8082,8083 -RemoteAddress 192.168.10.0/23 -Action Allow -Profile Private
```

Jangan membuat aturan untuk port 8000. Jangan membuka port router ke internet. Jika demo dilakukan beda lokasi, Tailscale bersifat opsional dan aturan dibatasi pada subnet Tailscale; cek dulu `tailscale status` dan kuota yang tersedia.

## Pemeriksaan di dalam VM

Pastikan hanya Nginx yang mendengar pada port 80 dan Gunicorn tetap di loopback:

```bash
sudo ss -ltnp
curl -s http://127.0.0.1/api/health
```

Periksa pula `sudo systemctl status nginx` dan `sudo systemctl status bankguard`. Jika ada masalah pada aplikasi, lihat `sudo journalctl -u bankguard`.

## Bukti pengujian yang harus diisi

| VM | URL host | Hasil `/api/health` | Nama instance | URL perangkat lain | Screenshot |
|---|---|---|---|---|---|
| BankGuard-01 | belum diuji | belum diuji | belum diuji | belum diuji | belum ada |
| BankGuard-02 | belum diuji | belum diuji | belum diuji | belum ada | belum ada |
| BankGuard-03 | belum diuji | belum diuji | belum diuji | belum ada | belum ada |

Jika Wi-Fi menghalangi akses antarperangkat, catat kendalanya dan siapkan demo lewat LAN langsung atau Tailscale. Jangan sertakan password, token, secret, atau screenshot yang menampilkannya.

## Tanda JR-01 selesai

- [x] Tabel port dan alamat uji tersedia di dokumen ini.
- [x] Port 8000 dinyatakan tertutup untuk jaringan.
- [ ] Commit, push ke `infra/network`, dan PR ke `main` dengan `Refs #8`.
- [ ] Ketua memeriksa dan menyetujui.

Penerapan NAT, firewall, dan pengisian hasil uji aktual menjadi bagian JR-02, JR-03, dan JR-04. JR-01 tidak perlu menunggu VM untuk selesai.

