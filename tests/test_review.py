import unittest

from tools.review import parse


class ReportTest(unittest.TestCase):
    def test_missing_summary(self):
        with self.assertRaises(ValueError):
            parse("process finished", "dynamic")

    def test_wrong_suite(self):
        with self.assertRaises(ValueError):
            parse('{"passed":true,"suite":"stress"}', "dynamic")

    def test_trace_completeness(self):
        for stamps, expected in [(range(10), True), (range(9), False), ([1]*10, False)]:
            with self.subTest(stamps=stamps):
                log = "".join('[probe] TUG_FRAME {"stamp_ns":%d}\n' % i for i in stamps)
                result = parse(log + '[probe] {"passed":true}', "gazebo")
                self.assertEqual(result["trace_ok"], expected)
