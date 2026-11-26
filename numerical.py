"""Bounded symbolic parsing and real-valued numerical methods."""
import ast
import math
import re
import warnings

import numpy as np
import sympy as sp
from scipy.integrate import IntegrationWarning, quad
from sympy.calculus.util import continuous_domain

X = sp.Symbol('x', real=True)
FUNCTIONS = {name: getattr(sp, name) for name in ('sin', 'cos', 'tan', 'exp', 'sqrt', 'log')}
FUNCTIONS['ln'] = sp.log
NAMES = {'x': X, 'pi': sp.pi, 'e': sp.E}


def parse(text: str) -> sp.Expr:
    """Construct SymPy objects from an allowlisted AST; never evaluate source."""
    if not isinstance(text, str) or not text.strip() or len(text) > 240:
        raise ValueError('กรอกฟังก์ชันความยาว 1–240 ตัวอักษร')
    text = text.replace('^', '**').replace('π', 'pi').replace('×', '*').replace('÷', '/')
    tokens = re.findall(r'\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?|[A-Za-z_]+|\*\*|[^\s]', text)
    expanded = []
    for i, token in enumerate(tokens):
        if re.fullmatch(r'[A-Za-z_]+', token) and token not in NAMES and token not in FUNCTIONS:
            raise ValueError('อนุญาตเฉพาะ x, pi, e, sin, cos, tan, ln, log, exp, sqrt')
        if token not in {'+', '-', '*', '/', '**', '(', ')'} and token not in NAMES and token not in FUNCTIONS and not re.fullmatch(r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', token):
            raise ValueError('พบสัญลักษณ์ที่ไม่อนุญาต')
        if i:
            prev = tokens[i-1]
            end = prev == ')' or prev in NAMES or prev[0].isdigit() or prev[0] == '.'
            start = token == '(' or token in NAMES or token in FUNCTIONS
            if end and start:
                expanded.append('*')
        expanded.append(token)
    try:
        tree = ast.parse(' '.join(expanded), mode='eval')
    except (SyntaxError, RecursionError) as exc:
        raise ValueError('รูปแบบฟังก์ชันไม่ถูกต้อง') from exc
    if len(list(ast.walk(tree))) > 100:
        raise ValueError('นิพจน์ซับซ้อนเกินไป (สูงสุด 100 AST nodes)')

    def build(node: ast.AST, depth: int = 0) -> sp.Expr:
        if depth > 16:
            raise ValueError('นิพจน์ซ้อนกันลึกเกินไป')
        if isinstance(node, ast.Constant) and type(node.value) in (float, int):
            if not math.isfinite(node.value) or abs(node.value) > 1e100:
                raise ValueError('ค่าคงที่มีขนาดใหญ่เกินไป')
            return sp.Number(node.value)
        if isinstance(node, ast.Name) and node.id in NAMES:
            return NAMES[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            val = build(node.operand, depth+1)
            return val if isinstance(node.op, ast.UAdd) else sp.Mul(-1, val, evaluate=False)
        if isinstance(node, ast.BinOp):
            a, b = build(node.left, depth+1), build(node.right, depth+1)
            if isinstance(node.op, ast.Add):
                return sp.Add(a, b, evaluate=False)
            if isinstance(node.op, ast.Sub):
                return sp.Add(a, sp.Mul(-1, b, evaluate=False), evaluate=False)
            if isinstance(node.op, ast.Mult):
                return sp.Mul(a, b, evaluate=False)
            if isinstance(node.op, ast.Div):
                return sp.Mul(a, sp.Pow(b, -1, evaluate=False), evaluate=False)
            if isinstance(node.op, ast.Pow):
                if b.has(sp.Pow) or (b.is_number and abs(float(b)) > 1000):
                    raise ValueError('เลขชี้กำลังซับซ้อนหรือใหญ่เกินไป')
                return sp.Pow(a, b, evaluate=False)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords:
            return FUNCTIONS[node.func.id](build(node.args[0], depth+1), evaluate=False)
        raise ValueError('นิพจน์นี้ไม่ได้รับอนุญาต')

    return build(tree.body)


def number(data: dict, key: str, default: float | None = None) -> float:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > 1e100:
        raise ValueError(f'{key} ต้องเป็นจำนวนจริงจำกัด (ขนาดไม่เกิน 1e100)')
    return float(value)


def evaluate(expr: sp.Expr, value: float) -> float:
    """Reject complex, undefined and overflowing evaluations."""
    try:
        result = complex(expr.subs(X, value).doit().evalf())
        if result.imag != 0 or not math.isfinite(result.real):
            raise ValueError
        return result.real
    except (TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        raise ValueError(f'ฟังก์ชันไม่ให้ค่าจริงจำกัดที่ x = {value:.10g}') from exc


def continuous(expr: sp.Expr, a: float, b: float) -> bool | None:
    """Prove continuity, preserving singularities of unevaluated input."""
    try:
        interval = sp.Interval(min(a, b), max(a, b))
        # Check each original subtree so cancellation cannot hide a hole.
        for part in sp.preorder_traversal(expr):
            if isinstance(part, sp.Expr) and part.has(X):
                subset = interval.is_subset(continuous_domain(part, X, sp.S.Reals))
                if subset is not True:
                    return False if subset is False else None
        return True
    except (NotImplementedError, ValueError, TypeError):
        return None


def bracket(expr: sp.Expr, data: dict) -> dict:
    """Check endpoint roots, sign change and interval continuity separately."""
    a, b = number(data, 'xl'), number(data, 'xr')
    if a >= b:
        raise ValueError('ต้องกำหนด xl < xr')
    fa, fb = evaluate(expr, a), evaluate(expr, b)
    continuity = continuous(expr, a, b)
    root = a if fa == 0 else b if fb == 0 else None
    opposite = (fa < 0) != (fb < 0)
    if root is not None:
        status, message = 'endpoint', 'พบรากที่ปลายช่วง'
    elif continuity is not True:
        status, message = 'uncertain', 'ไม่สามารถยืนยันความต่อเนื่องหรือการคร่อมรากได้ จึงไม่เริ่ม Bracketing Method'
    elif opposite:
        status, message = 'bracketed', 'ตรวจพบการคร่อมราก — ฟังก์ชันต่อเนื่องและค่าปลายช่วงมีเครื่องหมายตรงข้าม'
    else:
        status, message = 'no_sign_change', 'ไม่พบการเปลี่ยนเครื่องหมายที่ปลายช่วง — ใช้ช่วงนี้กับ Bracketing Method ไม่ได้ แต่ไม่ได้แปลว่าไม่มีราก'
    product = fa * fb
    return dict(status=status, message=message, xl=a, xr=b, f_xl=fa, f_xr=fb,
                product=product if math.isfinite(product) else None, continuity=continuity, endpoint_root=root)


def graph(expr: sp.Expr, a: float, b: float) -> dict:
    """Sample only proven continuous segments; insert gaps at domain boundaries."""
    if a >= b:
        raise ValueError('ขอบเขตกราฟต้องเรียงจากน้อยไปมาก')
    try:
        domain = sp.S.Reals
        for part in sp.preorder_traversal(expr):
            if isinstance(part, sp.Expr) and part.has(X):
                domain = domain.intersect(continuous_domain(part, X, sp.S.Reals))
        region = domain.intersect(sp.Interval(a, b))
        segments = list(region.args) if isinstance(region, sp.Union) else [region]
        if not all(isinstance(s, sp.Interval) for s in segments):
            raise ValueError
    except (NotImplementedError, TypeError, ValueError):
        return dict(x=[], y=[], warning='ไม่สามารถยืนยันช่วงต่อเนื่องสำหรับกราฟ จึงไม่เชื่อมเส้น')
    xs, ys = [], []
    for seg in segments:
        lo, hi = float(seg.start), float(seg.end)
        pad = max((hi-lo)*1e-5, 1e-12)
        lo += pad if seg.left_open else 0
        hi -= pad if seg.right_open else 0
        # shortcut: fixed sampling can miss rapid oscillations; use adaptive sampling if needed.
        for point in np.linspace(lo, hi, 240):
            xs.append(float(point))
            try:
                ys.append(evaluate(expr, float(point)))
            except ValueError:
                ys.append(None)
        xs.append(None)
        ys.append(None)
    return dict(x=xs, y=ys, warning=None)


def solve(data: dict) -> dict:
    """Run classical methods, accepting only zero or residual tolerance as success."""
    expr = parse(data.get('function'))
    method = data.get('method')
    if method not in ('bisection', 'false_position', 'newton'):
        raise ValueError('method ต้องเป็น bisection, false_position หรือ newton')
    tol = number(data, 'tolerance', 1e-6)
    count = data.get('max_iterations', 100)
    if not 1e-14 <= tol <= 1:
        raise ValueError('tolerance ต้องอยู่ระหว่าง 1e-14 และ 1 (absolute residual)')
    if type(count) is not int or not 1 <= count <= 500:
        raise ValueError('max_iterations ต้องเป็นจำนวนเต็ม 1–500')
    derivative = sp.diff(expr, X)
    rows, steps, notices = [], [], []
    check = None
    status, reason = 'max_iterations', 'ครบจำนวนรอบสูงสุด แต่ residual ยังเกิน tolerance'
    root, residual, error = None, None, None
    initial = None
    if method != 'newton':
        check = bracket(expr, data)
        a, b, fa, fb = check['xl'], check['xr'], check['f_xl'], check['f_xr']
        initial = [a, b]
        if check['endpoint_root'] is not None:
            root, residual, status, reason = check['endpoint_root'], 0., 'exact_root', 'พบ f(x) = 0 ที่ปลายช่วง'
        elif check['status'] != 'bracketed':
            return dict(success=False, convergence_status='invalid_input', stopping_reason=check['message'], bracketing=check,
                        method=method, original_function=sp.latex(expr), derivative=sp.latex(derivative), root=None,
                        f_at_root=None, iterations=0, final_error=None, iteration_table=[], steps=[], graph_data=None, warnings=[])
    else:
        current = number(data, 'x0')
        initial = [current-2, current+2]
    prev, history = None, []
    if root is None:
        for i in range(1, count+1):
            try:
                if method == 'newton':
                    fcurrent = evaluate(expr, current)
                    if abs(fcurrent) <= tol:
                        root, residual = current, fcurrent
                        status = 'exact_root' if fcurrent == 0 else 'converged'
                        reason = 'ค่าเริ่มต้น/ค่าปัจจุบันผ่านเกณฑ์ absolute residual'
                        break
                    slope = evaluate(derivative, current)
                    if abs(slope) <= 1e-14:
                        raise ValueError('อนุพันธ์เป็นศูนย์หรือใกล้ศูนย์ ไม่สามารถหารได้')
                    candidate = current-fcurrent/slope
                    row = dict(iteration=i, x_n=current, f_xn=fcurrent, derivative=slope, x_next=candidate)
                    formula = rf'x_{{{i}}}={current:.12g}-\frac{{{fcurrent:.12g}}}{{{slope:.12g}}}={candidate:.12g}'
                    old = current
                else:
                    if (fa < 0) == (fb < 0):
                        raise ValueError('ช่วงไม่คร่อมรากแล้ว')
                    if method == 'bisection':
                        candidate = a+(b-a)/2
                        formula = rf'x_m=\frac{{{a:.12g}+{b:.12g}}}{{2}}={candidate:.12g}'
                    else:
                        scale = max(abs(fa), abs(fb))
                        denominator = fb/scale-fa/scale
                        if abs(denominator) < 1e-14:
                            raise ValueError('ตัวหารของ False Position ใกล้ศูนย์')
                        candidate = a-(fa/scale)*(b-a)/denominator
                        formula = rf'x_{{est}}=\frac{{({a:.12g})({fb:.12g})-({b:.12g})({fa:.12g})}}{{{fb:.12g}-({fa:.12g})}}={candidate:.12g}'
                    row = dict(iteration=i, xl=a, xr=b, f_xl=fa, f_xr=fb, x_est=candidate)
                    old = prev
                if not math.isfinite(candidate) or abs(candidate) > 1e100:
                    raise ValueError('ค่าประมาณลู่ออกหรือเกิด numerical overflow')
                fc = evaluate(expr, candidate)
                delta = abs(candidate-old) if old is not None else None
                error = (delta/abs(candidate)*100) if delta is not None and candidate != 0 else None
                if error is not None and not math.isfinite(error):
                    error = None
                row.update(f_est=fc, error_percent=error, absolute_step=delta)
                root, residual = candidate, fc
                if method != 'newton':
                    if fc == 0:
                        new_a, new_b = candidate, candidate
                    elif (fa < 0) != (fc < 0):
                        new_a, new_b = a, candidate
                    else:
                        new_a, new_b = candidate, b
                    row.update(next_xl=new_a, next_xr=new_b)
                    detail = f'f(x_est) = {fc:.12g}; เปรียบเทียบเครื่องหมายแล้วปรับช่วงเป็น [{new_a:.12g}, {new_b:.12g}]'
                else:
                    detail = f'f(x_next) = {fc:.12g}; ใช้ x0 ของรอบถัดไป = {candidate:.12g}'
                rows.append(row)
                steps.append(dict(iteration=i, formula=formula, explanation=detail,
                                  error=f'Absolute step = {delta}; Ea (%) = {error if error is not None else "ไม่กำหนด (รอบแรกหรือ x ใหม่เป็นศูนย์)"}'))
                if abs(fc) <= tol:
                    status = 'exact_root' if fc == 0 else 'converged'
                    reason = 'f(x) = 0 ในเลข floating-point' if fc == 0 else f'|f(x)| ≤ {tol:g} (absolute residual tolerance)'
                    break
                if old is not None and candidate == old:
                    status, reason = 'numerical_failure', 'Stagnation: ค่าประมาณไม่เปลี่ยน แต่ residual ยังไม่ผ่านเกณฑ์'
                    break
                if method == 'newton' and candidate in history[-8:]:
                    status, reason = 'numerical_failure', 'Oscillation: ค่าประมาณวนซ้ำ แต่ไม่ผ่านเกณฑ์ residual'
                    break
                history.append(candidate)
                if method == 'newton':
                    current = candidate
                else:
                    a, b = new_a, new_b
                    fa, fb = (fa, fc) if b == candidate else (fc, fb)
                    prev = candidate
            except (ValueError, OverflowError, ZeroDivisionError) as exc:
                status, reason = 'numerical_failure', str(exc)
                break
    if method == 'false_position' and status == 'max_iterations':
        notices.append('Classical Regula Falsi อาจตรึงปลายช่วงด้านหนึ่งและลู่เข้าช้า; ลอง Bisection หรือเพิ่มจำนวนรอบ')
    points = initial + ([root] if root is not None else [])
    lo, hi = min(points), max(points)
    pad = max((hi-lo)*.2, .5)
    return dict(success=status in ('converged', 'exact_root'), method=method,
                original_function=sp.latex(expr), derivative=sp.latex(derivative), root=root, f_at_root=residual,
                iterations=len(rows), final_error=error, convergence_status=status, stopping_reason=reason,
                bracketing=check, iteration_table=rows, steps=steps, warnings=notices,
                initial_interval=initial if method != 'newton' else None, tolerance=tol,
                graph_data=graph(expr, lo-pad, hi+pad))


def calculus(data: dict) -> dict:
    """Differentiate and integrate independently of root solving."""
    expr = parse(data.get('function'))
    derivative = sp.simplify(sp.diff(expr, X))
    anti = sp.integrate(expr, X)
    closed = not anti.has(sp.Integral)
    result = dict(success=True, function=sp.latex(expr), derivative=sp.latex(derivative),
                  antiderivative=sp.latex(anti) if closed else None,
                  integral_message='F(x) + C' if closed else 'ไม่พบ Closed-form Antiderivative ที่รองรับ', definite=None)
    if 'a' in data or 'b' in data:
        a, b = number(data, 'a'), number(data, 'b')
        if continuous(expr, a, b) is not True:
            raise ValueError('ไม่รองรับปริพันธ์ improper หรือช่วงที่มี singularity/ยังยืนยันความต่อเนื่องไม่ได้')
        evaluate(expr, a)
        evaluate(expr, b)
        with warnings.catch_warnings():
            warnings.simplefilter('error', IntegrationWarning)
            try:
                value, err = quad(lambda t: evaluate(expr, t), a, b, epsabs=1e-9, epsrel=1e-9, limit=100)
            except IntegrationWarning as exc:
                raise ValueError('Numerical integration ไม่ผ่านเกณฑ์ความแม่นยำ') from exc
        if not math.isfinite(value) or not math.isfinite(err):
            raise ValueError('ผลปริพันธ์ไม่ใช่จำนวนจำกัด')
        symbolic = None
        if closed:
            candidate = anti.subs(X, sp.Rational(str(b)))-anti.subs(X, sp.Rational(str(a)))
            try:
                symbolic_value = complex(candidate.evalf())
                if symbolic_value.imag == 0 and math.isfinite(symbolic_value.real) and abs(symbolic_value.real-value) <= max(1e-8, err*10, abs(value)*1e-8):
                    symbolic = sp.latex(candidate)
            except (TypeError, ValueError):
                pass
        result['definite'] = dict(a=a, b=b, value=value, estimated_error=err, symbolic=symbolic,
                                  graph=graph(expr, min(a,b), max(a,b)) if a != b else None)
    return result


def dispatch(action: str, data: dict) -> dict:
    if action == 'calculate':
        return solve(data)
    if action == 'calculus':
        return calculus(data)
    expr = parse(data.get('function'))
    if action == 'check-bracketing':
        return dict(success=True, bracketing=bracket(expr, data))
    return dict(success=True, graph_data=graph(expr, number(data, 'a', -5), number(data, 'b', 5)))
