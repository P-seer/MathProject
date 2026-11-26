import math
import unittest
from unittest.mock import patch
import sympy as sp
from scipy.optimize import brentq
from numerical import X, bracket, calculus, evaluate, graph, parse, solve
from app import app

class NumericalTests(unittest.TestCase):
    def request(self, **kwargs):
        return dict(function='x^3-x-2', method='bisection', xl=1, xr=2,
                    x0=1.5, tolerance=1e-8, max_iterations=100, **kwargs)

    def test_three_methods_against_scipy(self):
        expected = brentq(lambda x:x**3-x-2, 1, 2)
        for method in ['bisection','false_position','newton']:
            with self.subTest(method=method):
                data = self.request(); data['method'] = method
                r = solve(data)
                self.assertTrue(r['success'])
                self.assertAlmostEqual(r['root'], expected, places=7)
                self.assertLessEqual(abs(r['f_at_root']), data['tolerance'])
                self.assertEqual(len(r['steps']),len(r['iteration_table']))
                for row in r['iteration_table']:
                    self.assertAlmostEqual(row['f_est'],evaluate(parse(data['function']),row.get('x_est',row.get('x_next'))))
                    if method != 'newton':
                        self.assertLessEqual(row['xl'],row['x_est'])
                        self.assertLessEqual(row['x_est'],row['xr'])

    def test_endpoint(self):
        d=self.request();d.update(function='x^2-4',xl=2,xr=4)
        r=solve(d);self.assertEqual(r['root'],2);self.assertEqual(r['iterations'],0)
        self.assertEqual(r['convergence_status'],'exact_root')

    def test_no_sign_change_and_touching_root(self):
        for expression in ['x^2','x^2+1']:
            r=bracket(parse(expression),{'xl':-1,'xr':1})
            self.assertEqual(r['status'],'no_sign_change')
        d=self.request();d.update(function='x^2',method='newton',x0=1)
        self.assertTrue(solve(d)['success'])

    def test_discontinuity_and_cancelled_hole(self):
        for expression in ['1/x','x/x','(x^2-1)/(x-1)','tan(x)']:
            with self.subTest(expression=expression):
                self.assertEqual(bracket(parse(expression),{'xl':-2,'xr':2})['status'],'uncertain')
        g=graph(parse('1/x'),-1,1)
        self.assertIn(None,g['x'])
        self.assertEqual(g['x'].count(None),2)

    def test_derivative_zero(self):
        d=self.request();d.update(function='x^2+1',method='newton',x0=0)
        r=solve(d);self.assertFalse(r['success']);self.assertEqual(r['convergence_status'],'numerical_failure')

    def test_oscillation(self):
        d=self.request();d.update(function='x^3-2*x+2',method='newton',x0=0)
        r=solve(d);self.assertFalse(r['success']);self.assertIn('Oscillation',r['stopping_reason'])

    def test_max_iterations(self):
        d=self.request();d['max_iterations']=1
        r=solve(d);self.assertFalse(r['success']);self.assertEqual(r['convergence_status'],'max_iterations')

    def test_zero_midpoint(self):
        d=self.request();d.update(function='x',xl=-1,xr=1)
        r=solve(d);self.assertEqual(r['root'],0);self.assertIsNone(r['final_error'])

    def test_overflow_and_domain(self):
        for expression,x in [('exp(x)',1000),('sqrt(x)',-1),('ln(x)',0)]:
            with self.assertRaises(ValueError): evaluate(parse(expression),x)

    def test_parser_math(self):
        for source, expected in [('2x+3(x+1)',13),('x**2',4),('sin(pi/2)',1),('ln(e)',1),('-x^2',-4)]:
            self.assertAlmostEqual(evaluate(parse(source),2),expected)

    def test_parser_security(self):
        for source in ["__import__('os').system('dir')",'x.__class__','[x for x in range(3)]','lambda:1','sin(x,2)','y+1','x=2','open(x)','x[0]','2;3','1e999','9^9^9','sin(','', 'True','x//2','x%2']:
            with self.subTest(source=source):
                with self.assertRaises(ValueError):parse(source)
        with self.assertRaises(ValueError):parse('x'*241)

    def test_calculus(self):
        r=calculus({'function':'x^2','a':0,'b':1})
        self.assertEqual(r['derivative'],'2 x')
        self.assertEqual(r['antiderivative'],r'\frac{x^{3}}{3}')
        self.assertAlmostEqual(r['definite']['value'],1/3)
        self.assertLess(r['definite']['estimated_error'],1e-8)
        self.assertAlmostEqual(calculus({'function':'x','a':1,'b':0})['definite']['value'],-.5)
        self.assertEqual(calculus({'function':'x','a':1,'b':1})['definite']['value'],0)

    def test_integral_singularity_rejected(self):
        for source in ['1/x','1/sqrt(x)']:
            with self.assertRaises(ValueError):calculus({'function':source,'a':0,'b':1})

    def test_bad_parameters(self):
        for field,value in [('max_iterations',True),('max_iterations',2.5),('max_iterations',501),('tolerance',0),('xl',float('nan')),('xr',-1),('method','other')]:
            d=self.request();d[field]=value
            with self.subTest(field=field):
                with self.assertRaises(ValueError):solve(d)

class ApiTests(unittest.TestCase):
    def setUp(self):self.client=app.test_client()
    def test_page(self):self.assertEqual(self.client.get('/').status_code,200)
    def test_json_validation(self):
        for data in [[],None,'x']:
            response=self.client.post('/api/calculate',json=data)
            self.assertIn(response.status_code,[400,415]);self.assertFalse(response.json['success'])
        self.assertEqual(self.client.post('/api/calculate',data='{',content_type='application/json').status_code,400)
        self.assertEqual(self.client.post('/api/calculate',data='x'*9000,content_type='application/json').status_code,413)
    def test_api_success_and_errors(self):
        response=self.client.post('/api/calculate',json={'function':'x^2-4','method':'bisection','xl':0,'xr':3})
        self.assertEqual(response.status_code,200);self.assertTrue(response.json['success'])
        response=self.client.post('/api/calculate',json={'function':'__import__(x)'})
        self.assertEqual(response.status_code,400);self.assertFalse(response.json['success'])
        self.assertEqual(self.client.post('/api/unknown',json={}).status_code,404)
    def test_independent_endpoints(self):
        for path,data,key in [('check-bracketing',{'function':'x','xl':-1,'xr':1},'bracketing'),('calculus',{'function':'x^2'},'derivative'),('graph',{'function':'x','a':-1,'b':1},'graph_data')]:
            response=self.client.post('/api/'+path,json=data)
            self.assertEqual(response.status_code,200)
            self.assertIn(key,response.json)
    def test_timeout_and_origin(self):
        with patch('app.TIMEOUT',0):
            response=self.client.post('/api/calculus',json={'function':'x'})
            self.assertEqual(response.status_code,408)
        self.assertEqual(self.client.post('/api/calculate',json={},headers={'Origin':'https://other.test'}).status_code,403)

if __name__ == '__main__':unittest.main()
