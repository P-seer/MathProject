# Numerical Methods Calculator

เว็บคำนวณหารากสมการภาษาไทยสำหรับใช้บนคอมพิวเตอร์ส่วนตัว ด้วย Flask และ Python 3.11 ขึ้นไป ใช้งานที่ `http://127.0.0.1:5000` ไม่มีฐานข้อมูล บัญชีผู้ใช้ Cloud หรือ API ภายนอกสำหรับคำนวณ

## ความสามารถ

- Bisection, Classical False Position (Regula Falsi), Newton-Raphson พร้อมอนุพันธ์อัตโนมัติ
- ตรวจช่วงคร่อมรากแยกจากการคำนวณ และแยกรากปลายช่วงออกจากกรณีไม่มี sign change
- วิธีทำภาษาไทยพร้อมสูตร MathJax แทนค่าจริงทุก iteration ตาราง และกราฟ Plotly ที่เลือก iteration ได้
- กราฟแสดงขอบเขตเริ่มต้น ขอบเขตรอบที่เลือก จุดประมาณราก เส้น secant/tangent และช่องว่างที่จุดไม่ต่อเนื่อง
- Calculus ทำงานอิสระ: อนุพันธ์อย่างง่าย ปริพันธ์ไม่จำกัดเขต และจำกัดเขตพร้อม estimated numerical error และ signed area
- แป้นคณิตศาสตร์แทรกที่ cursor, UI responsive, loading state, error state และ reset
- ไฟล์ JavaScript ทั้งหมดอยู่ในเครื่อง ใช้งานออฟไลน์ได้หลังติดตั้ง

## สถาปัตยกรรม (Phase 1–3)

Browser → Fetch JSON → Flask → โปรเซสคำนวณแยก → SymPy/NumPy/SciPy → JSON → ตาราง/วิธีทำ/กราฟ

ใช้ไฟล์คำนวณร่วมเพื่อลดการทำซ้ำของ validation, bracketing และ stopping criteria ทั้งสามวิธี โครงสร้างเรียบง่ายแทนการแยกฟังก์ชันขนาดเล็กเป็นหลายโมดูล:

```text
app.py                  Flask routes, HTTP validation, process deadline
numerical.py            safe parser, validation, algorithms, calculus, graph
prepare_assets.py       ดาวน์โหลดไลบรารี Frontend แบบระบุเวอร์ชัน
requirements.txt        dependencies สำหรับ Python
api.schema.json         JSON Schema ของ request/response
README.md               เอกสารนี้
VERIFICATION.md         หลักฐานการตรวจสอบ
static/style.css        ธีม navy / purple / cyan และ responsive layout
static/app.js           UI, Fetch, MathJax, Plotly (ไม่คำนวณหารากใน JS)
static/vendor/          Plotly 2.35.2, MathJax 3.2.2
 templates/index.html   Jinja2 template
 tests/test_app.py      unittest ทั้ง algorithm, parser, calculus และ API
```

## ติดตั้งและเปิดใช้งาน (Phase 5)

ต้องมี Python 3.11+ และ pip การติดตั้ง dependencies/ดาวน์โหลด assets ครั้งแรกต้องต่ออินเทอร์เน็ต หลังจากนั้นการใช้งานเว็บไซต์ไม่ต้องใช้อินเทอร์เน็ต

### Windows PowerShell

เปิด terminal ในโฟลเดอร์โปรเจกต์:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python prepare_assets.py
python app.py
```

ถ้า PowerShell ไม่อนุญาต activate ไม่ต้องเปลี่ยน execution policy ให้ใช้ Python ของ venv โดยตรง:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe prepare_assets.py
.\.venv\Scripts\python.exe app.py
```

ไฟล์ vendor เตรียมไว้แล้วในโปรเจกต์นี้ จึงข้าม `prepare_assets.py` ได้หากไฟล์ยังครบ

### Windows Command Prompt

```bat
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
python prepare_assets.py
python app.py
```

### macOS / Linux

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python prepare_assets.py
python app.py
```

เปิด `http://127.0.0.1:5000` ใน browser หยุด server ด้วย Ctrl+C ค่าเริ่มต้น bind เฉพาะ 127.0.0.1 และ debug ปิด ไม่ต้องเปิดไฟล์ HTML โดยตรง

## วิธีใช้

1. เลือกวิธีและกรอก `x^3-x-2` หรือกดปุ่มตัวอย่าง
2. Bisection/False Position: ใส่ xl=1 และ xr=2 แล้วกด Check Bracketing
3. Newton-Raphson: ใส่ x0=1.5 ไม่บังคับ xl/xr หากต้องการตรวจช่วงเพิ่มให้เลือก checkbox ผลตรวจช่วงไม่ได้รับประกัน Newton convergence
4. กำหนด tolerance=0.000001 และจำนวนรอบสูงสุด=100 แล้วกดคำนวณ
5. Overview แสดงราก residual จำนวนรอบ และ error; Step-by-Step แสดงสูตรและค่าที่ใช้จริง; Iteration Table คลิกหรือกด Enter/Space บนแถวเพื่อเปิดกราฟรอบนั้น
6. Graph ลากเพื่อ zoom ใช้ toolbar เพื่อ pan/reset ดับเบิลคลิกคืนมุมมอง เส้นประสีเทาคือขอบเขตเริ่มต้น เส้นม่วงคือขอบเขตรอบที่เลือก เส้นเหลืองคือ midpoint/secant/tangent
7. Calculus ใช้ช่องฟังก์ชันเดิมได้โดยไม่ต้องหาราก เลือกว่าจะคำนวณจำกัดเขตหรือไม่ กรอก a/b แล้วกดคำนวณ Calculus สีเขียวแสดงส่วนที่ให้ค่าบวก สีแดงแสดงส่วนที่ให้ค่าลบ คำนึงถึงการกลับขอบเขตด้วย

`ln` และ `log` หมายถึง natural logarithm ฐาน e ทั้งคู่ มุม sin/cos/tan ใช้เรเดียน รองรับ `^`, `**`, `2x`, `3(x+1)`, `(x+1)(x-1)`, `pi`, `e`, `exp`, `sqrt` ไม่รองรับตัวแปรอื่นหรือฟังก์ชันที่อยู่นอก whitelist

## เกณฑ์และข้อจำกัดทางคณิตศาสตร์

- Tolerance = **absolute residual tolerance**: หยุดสำเร็จเมื่อ `abs(f(x)) <= tolerance` (ช่วง 1e-14 ถึง 1)
- Error (%) = `abs((x_new-x_old)/x_new)*100` แยกจาก tolerance; รอบแรกของ bracketing หรือ x_new=0 แสดง `—` และดู absolute step แทน
- residual เล็กไม่ได้รับประกันจำนวนหลักของ x โดยเฉพาะฟังก์ชันแบนหรือปรับสเกลมาน้อยมาก
- `exact_root` หมายถึงประเมินค่าเป็นศูนย์ด้วย floating-point ไม่ใช่บทพิสูจน์เชิงสัญลักษณ์
- `converged` ผ่าน tolerance, `max_iterations` ครบจำนวนรอบแต่ยังไม่ผ่าน, `numerical_failure` เกิด domain/overflow/derivative near zero/stagnation/oscillation, `invalid_input` อินพุตหรือช่วงไม่เหมาะสม
- Newton ปฏิเสธอนุพันธ์ขนาดไม่เกิน 1e-14 ซึ่งเป็นเกณฑ์แบบ absolute อาจต้องปรับสเกลสมการที่มีค่าสัมประสิทธิ์เล็กมาก
- False Position เป็น Classical Regula Falsi ไม่แอบเปลี่ยนเป็น Illinois; ถ้าค่าซ้ำแต่ residual ไม่ผ่านจะรายงาน stagnation ถ้าตรึงปลายช่วงและหมดรอบจะแจ้งเรื่องการลู่เข้าช้า
- ตรวจความต่อเนื่องด้วย SymPy และตรวจ subtree เดิมเพื่อไม่ให้การตัดตัวประกอบซ่อนรูในโดเมน ถ้ายืนยันไม่ได้จะไม่เริ่ม bracketing; ไม่มี sign change ไม่ได้แปลว่าไม่มีราก
- ปริพันธ์จำกัดเขตรับขอบเขตจำกัดและช่วงที่พิสูจน์ความต่อเนื่องได้เท่านั้น **ตรวจพบแล้วปฏิเสธ improper integrals/singularities** ไม่คืนค่าที่อาจเป็น principal value โดยไม่แจ้ง
- ใช้ symbolic antiderivative เมื่อหาได้ และ SciPy quad ประเมินค่าจำกัดเขตพร้อม estimated error ตรวจความสอดคล้องก่อนแสดง symbolic definite result; ไม่ถือ Integral object เป็น closed-form result
- กราฟสุ่ม 240 จุดต่อช่วงต่อเนื่อง ไม่ใช่ตัวค้นหารากทุกจุดและอาจไม่แสดงรายละเอียดของการสั่นถี่มาก หากพิสูจน์ช่วงต่อเนื่องไม่ได้จะไม่เชื่อมเส้น
- Parser จำกัด 240 ตัวอักษร 100 AST nodes ความลึก 16 และเลขชี้กำลังค่าคงที่ไม่เกิน 1000 รับเฉพาะ grammar ที่กำหนด ไม่มี eval/exec/sympify/parse_expr กับ input
- API จำกัด body 8 KB, iteration 1–500, พร้อมกันไม่เกิน 2 งาน และ **20 วินาทีต่อคำขอ** รวม import/graph/symbolic work หากเกินจะ terminate โปรเซส งานที่ซับซ้อนอาจถูกหยุดก่อนมีคำตอบ

## API contract

ทุก POST ส่ง `Content-Type: application/json` ใช้ตัวเลข JSON จริง ไม่ใช่ string; schema ที่ `api.schema.json` ใช้ชื่อใน `$defs` ตาม endpoint

```json
{"method":"bisection","function":"x^3-x-2","xl":1,"xr":2,"tolerance":0.000001,"max_iterations":100}
```

- `POST /api/calculate`: method=`bisection|false_position|newton`; Newton ใช้ x0 แทน xl/xr
- `POST /api/check-bracketing`: function, xl, xr
- `POST /api/calculus`: function; a/b ต้องให้คู่กันเมื่อจะคำนวณจำกัดเขต
- `POST /api/graph`: function, a, b (default -5,5)
- `GET /`: หน้าเว็บ

Calculate response มี success, method, original_function/derivative (LaTeX), root, f_at_root, iterations, final_error (เปอร์เซ็นต์หรือ null), convergence_status, stopping_reason, bracketing, iteration_table, steps, graph_data, warnings

`success` ของ calculate หมายถึงผ่านเกณฑ์จริง ไม่ใช่แค่ request สำเร็จ; check-bracketing ต้องอ่าน bracketing.status แยกต่างหาก Graph ใช้ null เพื่อเว้นช่องว่าง ไม่ส่ง NaN/Infinity

HTTP 200 เมื่อได้ผลประเมินรวมถึงไม่ลู่เข้า/ช่วงไม่เหมาะสม, 400 ข้อมูลไม่ถูกต้อง, 403 cross-origin, 404 endpoint ไม่มี, 408 deadline, 413 payload ใหญ่, 415 ไม่ใช่ JSON, 422 symbolic engine failure, 429 งานเต็ม

Error response: `{"success":false,"error":"คำอธิบาย","convergence_status":"invalid_input"}` บาง infrastructure error มีเพียง success/error; ดู schema ของ Error

## Tests และการตรวจสอบ (Phase 4, 6)

```sh
python -m unittest discover -s tests -v
```

ใช้ unittest จาก standard library ไม่ต้องติดตั้ง test runner เพิ่ม ทดสอบ API ด้วย Flask test client ซึ่งใช้ worker process จริง ตรวจ timeout ด้วย deadline 0 เพื่อให้ทดสอบได้แน่นอน

| กรณี | Expected result |
|---|---|
| x^3-x-2, [1,2], ทั้ง 3 วิธี | รากประมาณ 1.5213797068 เทียบกับ scipy.optimize.brentq |
| x^2-4, [2,4] | รากปลายช่วง 2, 0 iterations |
| x^2+1, [-1,1] | ไม่พบ sign change ไม่รายงาน success |
| x^2, [-1,1] | ไม่พบ sign change แม้มีรากสัมผัสแกน |
| x^2, Newton x0=1 | residual ผ่าน tolerance |
| 1/x, [-2,2] | ปฏิเสธช่วงไม่ต่อเนื่อง; กราฟเว้นช่องว่าง |
| x/x, [-2,2] | ไม่ซ่อนรูที่ x=0 |
| x^2+1, Newton x0=0 | derivative zero, numerical_failure |
| x^3-2*x+2, Newton x0=0 | oscillation, ไม่ success |
| จำนวนรอบ=1, x^3-x-2 | max_iterations |
| d(x^2)/dx | 2x |
| integral x^2 dx | x^3/3 + C |
| integral x^2, [0,1] | 1/3, estimated error เล็ก |
| integral 1/x, [0,1] | ปฏิเสธ singularity |
| __import__, attribute, lambda, list comprehension | parser ปฏิเสธ |
| exp(1000), sqrt(-1), ln(0) | ปฏิเสธ nonfinite/domain |
| JSON array, bool iteration, NaN, invalid limits | ปฏิเสธ |

## Troubleshooting

- `ModuleNotFoundError`: ใช้ Python ใน `.venv` และติดตั้ง requirements ด้วย interpreter เดียวกัน
- หน้าไม่มีกราฟหรือสมการ: รัน `python prepare_assets.py` อีกครั้งแล้ว refresh; ไฟล์หลักต้องอยู่ที่ `static/vendor/plotly.min.js` และ `static/vendor/mathjax/tex-svg.js`
- Port 5000 ถูกใช้อยู่: ปิด server เดิม หรือแก้ port ในบรรทัด app.run และใช้ URL ให้ตรง
- ไม่พบ sign change: เลือกช่วงใหม่ หรือใช้ Newton ถ้ามีจุดเริ่มต้นเหมาะสม; ไม่ได้สรุปว่าไม่มีราก
- ได้ HTTP 408: ลดความซับซ้อนนิพจน์หรือขอบเขต; ปริพันธ์ symbolic บางรูปใช้เวลานาน
- ค่าลู่เข้าช้า: ตรวจ scale/tolerance และเลือกวิธีให้เหมาะกับโจทย์ อย่าตีความ max_iterations ว่าสำเร็จ
- Browser แสดงผลเก่า: reload หลังแก้ frontend; restart Flask หลังแก้ app.py (debug ปิด)

## Third-party assets

Plotly.js 2.35.2 (MIT) จาก cdn.plot.ly และ MathJax 3.2.2 (Apache-2.0) จาก npm registry ใช้ไฟล์ต้นฉบับและ license notice ของ library; `prepare_assets.py` ระบุ URL และเวอร์ชันไว้แน่นอน
