# -*- coding: utf-8 -*-
"""ab4_check.py のテスト

    python tools/test_ab4_check.py

わざと入れた違反をそれぞれ見つけることと、AB4 で通る書き方を指摘しないことを確かめる。
今のツール群のソースは、check.ps1 と CI が ab4_check.py そのもので調べる。
"""
import os
import subprocess
import sys
import tempfile
import unittest

import ab4_check
import ab4_slim

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ab4_check.Names()

# AB4 で通る書き方（紛らわしいもの）。1 件も指摘しない
CLEAN = '''#console
' AndAlso と Override と Function F cdecl(a As Long)
/* If a AndAlso b Then
   Dim c As Long = 4 */
Declare Function MyFmt cdecl Lib "user32" Alias "wsprintfA" (buf As *Byte, fmt As *Byte, ...) As Long
TypeDef PADD = *Function(p1 As Long, p2 As Long) As Long
Const INC(n) = n + 1
Enum Modes
    ModeA
    ModeB = 5
End Enum
Type PT
    x As Long
    y As Long
End Type
Class Base
Public
    Virtual Sub M(v As Long)
    Virtual Function N() As Long
End Class
Class Animal
    legs As Long
Public
    Sub Animal()
        legs = 4
    End Sub
    Function GetLegs() As Long
        GetLegs = legs
    End Function
End Class
Function Ov(a As Long) As Long
    Ov = a
End Function
Function Ov(a As Long, b As Long) As Long
    Ov = a + b
End Function
Function Name$(s As String) As String
    Name$ = Left$(s, 1) + Ex"\\"AndAlso\\"" + "Override ""x"" OrElse"
End Function
Dim v = 3 As Long
Dim tbl[1] = [[0, 1], [2, 3]] As PT
Dim one = [0, 1] As PT
Dim s1 As String
Dim i As Long, p As *PT, md As Modes
#ifdef _ACTBA64
If i = 0 AndAlso Lower$("A") = "a" Then i = 1
#endif
#ifndef _ACTBA64
i = 2
#endif
p = VarPtr(tbl[0]) : p->x = 1
For i = 0 To ELM(3)
    If i = 1 Then Continue
    If i = ModeB Then Exit For Else Print Ov(1), Ov(1, 2), INC(i)
Next
MessageBox(0,
    "a",
    "b",
    MB_OK
)
i = v +_
    p->y
s1 = "a"
print lstrlen("x"), StrPtr(s1)[0], TRUE, HIWORD(i), GetTickCount()
'''

# (項目, 違反の行, 前に置く行)
BAD = [
    ('andalso', 'If 1 = 1 AndAlso 2 = 2 Then Print 1', ''),
    ('andalso', 'If 1 = 1 oRELSE 2 = 2 Then Print 1', ''),
    ('name', 'Print Lower$("A")', ''),
    ('name', 'Dim q As LPVOID', ''),
    ('name', 'Print true', ''),
    ('name', 'Print lstrLen("a")', ''),
    ('include', '#include <Forms.sbp>', ''),
    ('cdecl', 'Function F cdecl(a As Long) As Long\nEnd Function', ''),
    ('cdecl', 'Sub F stdcall()\nEnd Sub', ''),
    ('cdecl', 'TypeDef PF = *Function cdecl(a As Long) As Long', ''),
    ('cdecl', 'Dim pf As *Sub cdecl(a As Long)', ''),
    ('strptr', 'Print MakeStr(StrPtr("main"))', ''),
    ('reserved', 'Declare Function FA Lib "kernel32" (ByVal def As VoidPtr) As Long', ''),
    ('reserved', 'Dim Def As Long', ''),
    ('dim-init', 'Dim c As Integer = 4', ''),
    ('dim-string', 'Dim s = "a" As String', ''),
    ('dim-string', 'Dim s$ = "a"', ''),
    ('nested-init', 'Dim q = [1, [2, 3]] As PT', 'Type PT:x As Long:End Type'),
    ('const-dup', 'Const KA = 1', 'Const KA = 1'),
    ('header-dup', 'Const MB_OK = 0', ''),
    ('header-dup', 'Declare Function GetTickCount Lib "kernel32" () As DWord', ''),
    ('header-dup', 'Type RECT\n    left As Long\nEnd Type', ''),
    ('literal', 'Print "綴り"', ''),
    ('virtual', 'Virtual Sub M()\nEnd Sub\nEnd Class', 'Class C\nPublic'),
    ('override', 'Override Sub M()\nEnd Sub\nEnd Class', 'Class C\nPublic'),
]


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, text, enc='utf-8'):
        path = os.path.join(self.tmp.name, name)
        with open(path, 'w', encoding=enc, newline='\r\n') as f:
            f.write(text)
        return path

    def check(self, path, vers=ab4_check.VERS):
        return ab4_check.check(path, vers, self.tmp.name, NAMES)

    def rules(self, text, **kw):
        return [(r, line) for _, line, r, _, _ in self.check(self.write('a.abp', text), **kw)]


class TestRules(Case):
    def test_clean(self):
        self.assertEqual(self.check(self.write('a.abp', CLEAN)), [])

    def test_bad(self):
        for rule, line, before in BAD:
            with self.subTest(line=line):
                head = '#console\n' + (before + '\n' if before else '')
                self.assertEqual(self.rules(head + line + '\n'), [(rule, head.count('\n') + 1)])

    def test_every_rule_is_tested(self):
        self.assertEqual({b[0] for b in BAD} | {'include-twice', 'idx'}, set(ab4_check.RULES))

    def test_local_name_does_not_hide_other_procs(self):
        text = '#console\nSub A()\n  Dim MathPi As Long\n  MathPi = 1\nEnd Sub\nSub B()\n  Print MathPi\nEnd Sub\n'
        self.assertEqual(self.rules(text), [('name', 7)])

    def test_line_number_after_continuation_and_comment(self):
        text = '#console\n/* a\nb */\nDim i As Long\ni = 1 +_\n    MathE()\nPrint StartsWithCI("a", "b")\n'
        self.assertEqual(self.rules(text), [('name', 6), ('name', 7)])


class TestVersions(Case):
    def test_only_in_424(self):
        path = self.write('a.abp', '#console\nPrint LANG_JAPANESE\n')
        self.assertEqual([x[4] for x in self.check(path)], [('420',)])
        self.assertEqual(self.check(path, ('424',)), [])

    def test_unverified_on_420(self):
        path = self.write('a.abp', '#console\nDim s = "a" As String\n')
        self.assertEqual([x[4] for x in self.check(path)], [('424',)])
        self.assertEqual(self.check(path, ('420',)), [])


class TestProject(Case):
    def project(self, idx, extra=()):
        for n in ('b', 'c') + tuple(extra):
            self.write(n + '.abp', 'Function F%s() As Long\nEnd Function\n' % n)
        self.write('a.idx', idx)
        self.write('a.abp', '#console\n#include "a.idx"\nPrint Fb()\n')
        return self.write('a.pj', '#NAME=a\n#SOURCE\na.abp\nb.abp\nc.abp\n')

    def test_ok(self):
        self.assertEqual(self.check(self.project('#include "b.abp"\n#include "c.abp"\n')), [])

    def test_missing_in_idx(self):
        got = self.check(self.project('#include "b.abp"\n'))
        self.assertEqual([x[:3] for x in got], [('a.pj', 5, 'idx')])

    def test_inactive_include_is_not_missing(self):
        pj = self.project('#include "b.abp"\n#ifdef _LINUX\n#include "c.abp"\n#endif\n')
        self.assertEqual(self.check(pj), [])

    def test_include_twice(self):
        got = self.check(self.project('#include "b.abp"\n#include "c.abp"\n#include "B.abp"\n'))
        self.assertEqual([x[:3] for x in got], [('a.idx', 3, 'include-twice')])

    def test_without_idx(self):
        self.write('b.abp', 'Function Fb() As Long\n  Fb = MathPi()\nEnd Function\n')
        self.write('a.abp', '#console\nPrint Fb()\n')
        got = self.check(self.write('a.pj', '#SOURCE\nb.abp\na.abp\n'))
        self.assertEqual([x[:3] for x in got], [('b.abp', 2, 'name')])


class TestExitCode(Case):
    def run_tool(self, *args):
        cmd = [sys.executable, os.path.join(HERE, 'ab4_check.py')] + list(args)
        r = subprocess.run(cmd, capture_output=True, encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        return r.returncode, r.stdout

    def test_codes(self):
        bad = self.write('bad.abp', '#console\nPrint MathPi()\n')
        code, out = self.run_tool(bad)
        self.assertEqual(code, 1)
        self.assertRegex(out, r'bad\.abp\(2\): "MathPi" は AB4 に無い名前 \[name\] \(AB4\.20 / AB4\.24\)')
        self.assertEqual(self.run_tool(self.write('ok.abp', '#console\nPrint 1\n'))[0], 0)
        self.assertEqual(self.run_tool(os.path.join(self.tmp.name, 'none.abp'))[0], 2)


class TestSlim(Case):
    def test_drops_blank_and_comment_lines_only(self):
        text = b"' a\r\n\r\n  ' b\r\nPrint \"x\"  ' c\r\n\t\r\n#ifdef Z\r\n#endif\r\n"
        self.assertEqual(ab4_slim.slim(text), b"Print \"x\"  ' c\r\n#ifdef Z\r\n#endif\r\n")

    def test_keeps_lines_after_continuation(self):
        text = b"i = 1 +_\n\n' a _\n' b\nPrint i\n"
        self.assertEqual(ab4_slim.slim(text), b"i = 1 +_\n\nPrint i\n")

    def test_count_follows_includes_once(self):
        self.write('b.abp', "' b\nPrint 1\n")
        self.write('a.idx', '#include "b.abp"\n#include "B.abp"\n')
        self.assertEqual(ab4_slim.count(self.write('a.abp', '#console\n\n#include "a.idx"\n')), 7)

    def test_count_skips_inactive_includes(self):
        self.write('big.abp', 'Print 1\n' * 100)
        self.write('small.abp', 'Print 2\n')
        main = self.write('a.abp', '#ifdef _ACTBA64\n#include "big.abp"\n#else\n#include "small.abp"\n#endif\n')
        self.assertEqual(ab4_slim.count(main), 6)

    def test_count_of_the_copy(self):
        self.assertEqual(ab4_slim.count(self.write('a.abp', "' a\n\nPrint 1\n"), ab4_slim.read), 1)

    def test_judge(self):
        self.assertEqual(ab4_slim.judge(50000, 60000)[0], 0)
        self.assertRegex(ab4_slim.judge(59000, 60000)[1], '^warning: ')
        self.assertEqual(ab4_slim.judge(60001, 60000)[0], 1)


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')        # 日本語を出せない CI でも、失敗の内容を最後まで出す
    unittest.main(testRunner=unittest.TextTestRunner(stream=sys.stdout))
