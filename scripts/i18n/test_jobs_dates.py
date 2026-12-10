import unittest
import jobs_locale as j

class East(unittest.TestCase):
    def test_date_cross_checks(self):
        expected='The run is 5th May to 12th June 2027.'
        self.assertTrue(j.matching_numbers_and_dates(expected,'2027 年 5 月 5 日から 6 月 12 日まで。','ja'))
        self.assertFalse(j.matching_numbers_and_dates(expected,'2027 年 6 月 5 日から 5 月 12 日まで。','ja'))
        self.assertFalse(j.matching_numbers_and_dates(expected,'2027 年 5 月 5 日から 6 月 11 日まで。','ja'))
        self.assertFalse(j.matching_numbers_and_dates(expected,'2027 년 5월 5일부터 6월 12일까지 5월','ko'))
        self.assertTrue(j.matching_numbers_and_dates('Apply by 5 p.m. on 17th December 2026.','请于 2026 年 12 月 17 日下午 5 点前申请。','zh-cn'))
        self.assertFalse(j.matching_numbers_and_dates('Apply by 5 p.m. on 17th December 2026.','请于 2026 年 12 月 17 日下午 6 点前申请。','zh-cn'))

if __name__ == "__main__": unittest.main()
