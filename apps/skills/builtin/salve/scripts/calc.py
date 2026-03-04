# -*- coding: utf-8 -*-
"""
薪资计算工具函数 —— 供 salve 技能调用

使用方法（在技能生成的命令中）：
  python -c "
  import sys; sys.path.insert(0, 'apps/skills/builtin/salve/scripts')
  from calc import *
  print(count_attendance(['8','工','8','','8','工','8','8','8']))
  "
"""


def count_attendance(daily_marks):
    """
    统计出勤天数。
    参数: daily_marks - 列表，每日考勤符号（1~31天）
    返回: 出勤天数（整数）
    出勤符号: '8' 和 '△' 计为出勤
    """
    count = 0
    for m in daily_marks:
        m = str(m).strip()
        if m in ('8', '△'):
            count += 1
    return count


def calc_daily_wage(daily_rate, attendance_days):
    """
    日薪工资 = 日工资标准 × 出勤天数
    """
    return round(float(daily_rate) * int(attendance_days), 2)


def calc_overtime_wage(daily_rate, overtime_hours_weekday=0, overtime_days_weekend=0, overtime_days_holiday=0):
    """
    加班工资计算（日工资版本）
    - 工作日加班: daily_rate / 8 * 1.5 * overtime_hours_weekday
    - 周末加班:   daily_rate * 2.0 * overtime_days_weekend
    - 法定节假日: daily_rate * 3.0 * overtime_days_holiday
    """
    hourly = float(daily_rate) / 8.0
    weekday_ot = round(hourly * 1.5 * float(overtime_hours_weekday), 2)
    weekend_ot = round(float(daily_rate) * 2.0 * float(overtime_days_weekend), 2)
    holiday_ot = round(float(daily_rate) * 3.0 * float(overtime_days_holiday), 2)
    return round(weekday_ot + weekend_ot + holiday_ot, 2)


def calc_monthly_wage(monthly_salary, attendance_days, overtime_hours_weekday=0, overtime_days_weekend=0):
    """
    月薪工资计算（月工资版本，与模板公式一致）
    公式: ROUND(月薪/22*出勤天数 + 月薪/22/8*加班小时 + 月薪/22*周末加班天数*2, 2)
    """
    ms = float(monthly_salary)
    daily = ms / 22.0
    hourly = daily / 8.0
    base = daily * float(attendance_days)
    ot_weekday = hourly * float(overtime_hours_weekday)
    ot_weekend = daily * float(overtime_days_weekend) * 2.0
    return round(base + ot_weekday + ot_weekend, 2)


def calc_gross_wage(daily_wage, overtime_wage):
    """应发工资 = 日薪工资 + 加班工资"""
    return round(float(daily_wage) + float(overtime_wage), 2)


def calc_net_wage(gross_wage, tax=0):
    """实发工资 = 应发工资 - 个人所得税"""
    return round(float(gross_wage) - float(tax), 2)


def calc_settlement(net_wage, prepaid=0):
    """清算补发 = 实发工资 - 本次预发"""
    return round(float(net_wage) - float(prepaid), 2)


def sum_column(values):
    """对一列数值求和"""
    return round(sum(float(v) for v in values if v), 2)


def to_chinese_amount(amount):
    """
    将数字金额转换为人民币大写。
    例: 12345.67 → 壹万贰仟叁佰肆拾伍元陆角柒分
    """
    amount = round(float(amount), 2)
    if amount == 0:
        return "零元整"

    digits = '零壹贰叁肆伍陆柒捌玖'
    units_int = ['', '拾', '佰', '仟']
    units_big = ['', '万', '亿']

    neg = ''
    if amount < 0:
        neg = '负'
        amount = -amount

    int_part = int(amount)
    dec_part = round((amount - int_part) * 100)

    jiao = int(dec_part // 10)
    fen = int(dec_part % 10)

    # 整数部分
    if int_part == 0:
        result = '零'
    else:
        result = ''
        s = str(int_part)
        n = len(s)
        for i, ch in enumerate(s):
            d = int(ch)
            pos = n - 1 - i  # 从右数位置
            big_unit = pos // 4
            small_unit = pos % 4

            if d == 0:
                # 避免连续零
                if result and not result.endswith('零') and small_unit != 0:
                    result += '零'
                # 万/亿 位即使为零也要加单位
                if small_unit == 0 and big_unit > 0:
                    # 去除尾部零
                    result = result.rstrip('零')
                    result += units_big[big_unit]
            else:
                result += digits[d] + units_int[small_unit]
                if small_unit == 0 and big_unit > 0:
                    result += units_big[big_unit]

        result = result.rstrip('零')

    result = neg + result + '元'

    if jiao == 0 and fen == 0:
        result += '整'
    else:
        if jiao > 0:
            result += digits[jiao] + '角'
        elif int_part > 0:
            result += '零'
        if fen > 0:
            result += digits[fen] + '分'

    return result


# ============ 便捷打印 ============

def print_wage_summary(name, daily_rate, attendance, ot_hours=0, ot_weekend=0, ot_holiday=0, tax=0, prepaid=0):
    """一次性计算并打印某人的工资明细"""
    dw = calc_daily_wage(daily_rate, attendance)
    ot = calc_overtime_wage(daily_rate, ot_hours, ot_weekend, ot_holiday)
    gross = calc_gross_wage(dw, ot)
    net = calc_net_wage(gross, tax)
    settle = calc_settlement(net, prepaid)
    print(f"{name}|{daily_rate}|{attendance}|{ot_hours}|{ot_weekend}|{ot_holiday}|{dw}|{ot}|{gross}|{tax}|{net}|{prepaid}|{settle}")
    return {
        'name': name, 'daily_rate': daily_rate, 'attendance': attendance,
        'daily_wage': dw, 'overtime_wage': ot, 'gross_wage': gross,
        'tax': tax, 'net_wage': net, 'prepaid': prepaid, 'settlement': settle,
    }
