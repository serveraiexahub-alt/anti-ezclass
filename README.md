# Anti EZClass (cloud)

เว็บเบราว์เซอร์ + AI ที่รันบน Vercel ฟรี (ไม่ต้องใช้มือถือเป็นเซิร์ฟเวอร์)

- `/` หน้าเว็บ (index.html)
- `/p?u=<url>` proxy ที่ถอด X-Frame-Options / CSP, ฉีด stealth, เขียนลิงก์กลับผ่าน proxy
- `/ai` relay ไป DeepSeek / OpenRouter (คีย์อยู่บนเซิร์ฟเวอร์)
- `/state` เก็บแท็บ (ไม่ถาวร — แท็บถูกเก็บใน localStorage ของเครื่องผู้ใช้เป็นหลัก)

## Deploy (ปุ่มเดียว)

1. กด **Deploy to Vercel**: https://vercel.com/new/clone?repository-url=https://github.com/serveraiexahub-alt/anti-ezclass
2. ล็อกอินด้วย GitHub (ฟรี ไม่ต้องใส่บัตร)
3. กด Deploy → ได้ลิงก์ถาวร `https://<project>.vercel.app`

## Environment Variables (สำคัญ)

| ชื่อ | ค่า |
| --- | --- |
| `DEEPSEEK_KEY` | คีย์ DeepSeek |
| `OPENROUTER_KEY` | คีย์ OpenRouter (ถ้าใช้) |
| `AI_GATE` | สตริงสุ่มยาว ๆ ใช้เป็นกุญแจล็อก `/ai` |

`/ai` จะตอบ **403** ทุกครั้งถ้าไม่ได้ส่ง `x-aez-key: <AI_GATE>` (หรือ `?k=<AI_GATE>`)
ถ้าไม่ตั้ง `AI_GATE` เลย = relay ปิดสนิท (fail closed) คนอื่นเอาไปเผาเครดิตไม่ได้

หมายเหตุ: Vercel Hobby ฟรี — ฟังก์ชันตื่นเองเมื่อมีคนเข้า ไม่กินเครื่องใคร
