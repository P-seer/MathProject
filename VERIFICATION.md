# ผลการตรวจสอบ — 25 ตุลาคม 2026

## Automated tests

คำสั่งที่รันจริง:

```text
.venv\Scripts\python -m unittest discover -s tests -v
Ran 19 tests in 16.917s
OK
```

ครอบคลุมทั้งสาม algorithm เทียบ scipy.optimize.brentq, รากปลายช่วง, ไม่มี sign change, รากสัมผัสแกน, discontinuity และรูที่ถูกตัดตัวประกอบ, derivative zero, oscillation, maximum iterations, zero midpoint, overflow/domain, parser allowlist/malicious input, symbolic calculus, definite integral และ singularity, parameter validation, HTTP JSON/errors, ทุก endpoint, timeout และ cross-origin

ตรวจเพิ่ม `node --check static/app.js` และ `python -m json.tool api.schema.json` ผ่าน

## Browser → API → Python → ผลบนหน้าเว็บ

ตรวจด้วย in-app browser ที่ http://127.0.0.1:5000 โดยใช้ฟังก์ชัน x^3-x-2, tolerance=1e-6:

| วิธี | Root ที่แสดง | Residual | รอบ |
|---|---:|---:|---:|
| Bisection | 1.521379709 | 1.449812981e-8 | 22 |
| False Position | 1.521379636 | -4.205769621e-7 | 13 |
| Newton-Raphson | 1.521379806 | 5.89387426e-7 | 2 |

- หน้าแรก HTTP 200 และ empty state พร้อมปุ่มตัวอย่าง
- กดคำนวณแล้วมี loading/disabled controls และอัปเดตผลโดยไม่ refresh
- MathJax แสดงสูตรสมการและอนุพันธ์ได้จริงจากไฟล์ local
- ตารางมีข้อมูล 22 รอบสำหรับ Bisection; คลิกรอบแรกเปิด Graph พร้อม marker และ midpoint
- Newton Graph แสดง Tangent พร้อมจุด iteration
- False Position Step-by-Step แสดงสูตรแทนค่าจริงและการปรับช่วงครบ 13 รอบ
- Calculus x^2 บน [0,1]: derivative 2x, antiderivative x^3/3 + C, integral 0.33333333333333337, estimated error 3.700743415e-15 และ signed-area graph
- ตรวจ console error ระหว่าง browser flow: ไม่พบ
- Desktop 1366px แสดงสองคอลัมน์; mobile viewport 390px แสดงคอลัมน์เดียว (grid column 347px, scrollWidth 375px) ไม่มี horizontal document overflow
- ภาพ: screenshots/desktop.png และ screenshots/mobile.png

## ขอบเขตการตรวจ

ทดสอบจริงบน Windows / Python 3.14.3; requirements-lock.txt บันทึกเวอร์ชันที่ใช้ ไม่ได้ทดสอบบน macOS/Linux หรือโทรศัพท์จริง ใช้ responsive viewport สำหรับ mobile

ไม่ได้ถอดการเชื่อมต่ออินเทอร์เน็ตทั้งเครื่อง แต่ตรวจการใช้งาน assets local และไม่มี remote runtime dependency ใน HTML/JS

พบข้อผิดพลาดในการทดสอบรอบแรก: SymPy unevaluated numeric cancellation ให้ 0.e-124 แทนศูนย์ที่ endpoint แก้ evaluate ให้ทำ numeric expression ด้วย doit ก่อน evalf แล้วรันทดสอบผ่านครบ
