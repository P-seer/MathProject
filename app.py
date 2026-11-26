"""Local Flask application with a hard deadline for each mathematical job."""
import multiprocessing as mp
import threading

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 8192
JOBS = threading.BoundedSemaphore(2)
TIMEOUT = 20


def worker(pipe, action: str, data: dict) -> None:
    try:
        from numerical import dispatch
        pipe.send((dispatch(action, data), 200))
    except (ValueError, TypeError, OverflowError, RecursionError, ZeroDivisionError) as exc:
        pipe.send((dict(success=False, convergence_status='invalid_input', error=str(exc)), 400))
    except Exception:
        pipe.send((dict(success=False, convergence_status='numerical_failure', error='ไม่สามารถประมวลผลนิพจน์นี้ได้'), 422))
    finally:
        pipe.close()


@app.get('/')
def index():
    return render_template('index.html')


@app.post('/api/<action>')
def api(action: str):
    """Validate JSON and isolate expensive symbolic work in a killable process."""
    if action not in {'calculate', 'calculus', 'check-bracketing', 'graph'}:
        return jsonify(success=False, error='ไม่พบ endpoint'), 404
    if request.headers.get('Origin') and request.headers['Origin'] != request.host_url.rstrip('/'):
        return jsonify(success=False, error='ไม่อนุญาตคำขอข้ามเว็บไซต์'), 403
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify(success=False, convergence_status='invalid_input', error='JSON ต้องเป็น object'), 400
    if not JOBS.acquire(blocking=False):
        return jsonify(success=False, error='กำลังประมวลผล กรุณาลองใหม่'), 429
    context = mp.get_context('spawn')
    parent, child = context.Pipe(duplex=False)
    process = context.Process(target=worker, args=(child, action, data))
    try:
        process.start()
        child.close()
        if parent.poll(TIMEOUT):
            try:
                result, status = parent.recv()
                return jsonify(result), status
            except EOFError:
                return jsonify(success=False, error='โปรเซสคำนวณหยุดทำงาน'), 422
        return jsonify(success=False, convergence_status='numerical_failure', error=f'ประมวลผลเกิน {TIMEOUT} วินาที กรุณาลดความซับซ้อน'), 408
    finally:
        if process.is_alive():
            process.terminate()
        if process.pid:
            process.join()
        parent.close()
        child.close()
        JOBS.release()


@app.errorhandler(HTTPException)
def http_error(error):
    return jsonify(success=False, convergence_status='invalid_input', error=error.description), error.code


if __name__ == '__main__':
    mp.freeze_support()
    app.run(host='127.0.0.1', port=5000, debug=False)
