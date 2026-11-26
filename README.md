# Anti EZClass (cloud)

เว็บเบราว์เซอร์ + AI ที่รันบน Vercel ฟรี (ไม่ต้องใช้มือถือเป็นเซิร์ฟเวอร์)

- `/` หน้าเว็บ (index.html)
- `/p?u=<url>` proxy ที่ถอด X-Frame-Options / CSP, ฉีด stealth, เขียนลิงก์กลับผ่าน proxy
- `/state` เก็บแท็บ (ไม่ถาวร — แท็บถูกเก็บใน localStorage ของเครื่องผู้ใช้เป็นหลัก)

## Deploy (ปุ่มเดียว)

1. กด **Deploy to Vercel**: https://vercel.com/new/clone?repository-url=https://github.com/serveraiexahub-alt/anti-ezclass
2. ล็อกอินด้วย GitHub (ฟรี ไม่ต้องใส่บัตร)
3. กด Deploy → ได้ลิงก์ถาวร `https://<project>.vercel.app`

หมายเหตุ: Vercel Hobby ฟรี — ฟังก์ชันตื่นเองเมื่อมีคนเข้า ไม่กินเครื่องใคร
