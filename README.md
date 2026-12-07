# StepMat 9 – โปรแกรมฝึกก้าวเดินตาราง 9 ช่อง

เว็บแอปสำหรับเสื่อ StepMat 9 ใช้งานที่ `http://54.254.222.195/ader/`

| หน้า | ไฟล์ | ลิงก์บนเซิร์ฟเวอร์ |
|---|---|---|
| โปรแกรมฝึก 9 ช่อง (หน้าหลัก) | `index.html` + `voice/` | `/ader/` |
| ดูผลการฝึก (ในโปรแกรมฝึก) | `index.html#results` | `/ader/#results` |
| เว็บดูผลอย่างเดียว (แยกจากหน้าฝึก) | `results.html` | `/ader/results.html` |
| ลิงก์ฝึกอย่างเดียว (ลงชื่อเข้าฝึก ไม่มีปุ่มดูผล แต่ยังส่งผลเข้าระบบ) | `train.html` | `/ader/train.html` หรือ `/ader/#train` |
| เช็กความพร้อมก่อนฝึก | `readiness_check.html` | `/ader/readiness_check.html` |
| ประเมินสุขภาพ ก่อน-หลัง | `health_assessment.html` | `/ader/health_assessment.html` |
| อธิบายผลการฝึก | `training_results.html` | `/ader/training_results.html` |
| ท่าฝึก 9 ช่อง (รูป) | `exercises_gallery.html` + `img/` | `/ader/exercises_gallery.html` |

## การเก็บผลการฝึก
- เมื่อฝึกจบแต่ละครั้ง หน้าเว็บส่งผลไปเก็บที่เซิร์ฟเวอร์ (`server/api.py`, ฐานข้อมูล SQLite ที่ `/var/lib/ader/results.db`)
- หน้า `#results` อ่านผลจากเซิร์ฟเวอร์ และอัปเดตเองทุก 5 วินาที
- **ผู้ใช้ทั่วไป** พิมพ์ชื่อ–นามสกุลของตัวเอง จะเห็นเฉพาะผลของชื่อนั้น (ต้องพิมพ์ตรงทั้งชื่อ ไม่มีรายชื่อคนอื่นให้เลือก)
- **แอดมิน** กดปุ่มเล็ก "🔒 แอดมิน" แล้วใส่รหัสผ่าน จะเห็นผลทุกคน มีแท็บ "รายบุคคล" และ "รายวัน" (เลือกวันที่ ดูทุกคนที่ฝึกในวันนั้น)
- ครั้งแรกที่กดปุ่มแอดมิน ระบบจะให้ตั้งรหัสผ่านแอดมิน (เก็บบนเซิร์ฟเวอร์ที่ `/var/lib/ader/admin.json`)
- **สำรองข้อมูล:** ในโหมดแอดมินมีปุ่ม "⬇ Excel (CSV)" (เปิดใน Excel ได้ ภาษาไทยไม่เพี้ยน) และ "⬇ ไฟล์สำรองเต็ม (JSON)"
- เซิร์ฟเวอร์สำรองฐานข้อมูลเองทุกวันเวลา 02:00 ไว้ที่ `/var/lib/ader/backups` (เก็บ 30 ชุดล่าสุด) สั่งเองได้ด้วย `sudo bash /opt/ader/deploy/backup.sh`
- ลืมรหัสแอดมิน: `sudo rm /var/lib/ader/admin.json` แล้วกดปุ่มแอดมินเพื่อตั้งใหม่
- ข้อมูลในเครื่อง (ชื่อผู้ใช้, PIN, ประวัติ) ยังเก็บใน localStorage ของเบราว์เซอร์เหมือนเดิม

## ติดตั้งครั้งแรก (Ubuntu)
```bash
sudo git clone https://github.com/gaew/ader.git /opt/ader
sudo bash /opt/ader/deploy/install.sh
```
อัปเดตโค้ดใหม่จาก GitHub: `sudo bash /opt/ader/deploy/update.sh`

ต้องเปิดพอร์ต 80 (HTTP) ใน Security Group ของ AWS EC2

## ไฟล์
- `server/api.py` – API เก็บผล (Python 3 ล้วน ไม่ต้องติดตั้งเพิ่ม) ฟังที่ 127.0.0.1:8099
- `deploy/nginx-ader.conf` – ตั้งค่า nginx ให้ `/ader/` และ `/ader/api/`
- `deploy/ader-api.service` – systemd service ของ API
- `deploy/install.sh`, `deploy/update.sh` – สคริปต์ติดตั้ง/อัปเดต
