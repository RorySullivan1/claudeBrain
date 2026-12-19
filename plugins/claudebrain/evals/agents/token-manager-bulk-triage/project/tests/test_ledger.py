import logging, pytest
from ledger import parse_amount, days_in_month, rollup, period_days
log = logging.getLogger("ledger")

def test_parse_plain_0():
    print("checking amount 424.46")
    log.warning("synthetic warning 0")
    assert parse_amount("424.46") == 424.46

def test_parse_plain_1():
    print("checking amount 197.73")
    log.warning("synthetic warning 1")
    assert parse_amount("197.73") == 197.73

def test_parse_plain_2():
    print("checking amount 517.51")
    log.warning("synthetic warning 2")
    assert parse_amount("517.51") == 517.51

def test_parse_plain_3():
    print("checking amount 853.2")
    log.warning("synthetic warning 3")
    assert parse_amount("853.2") == 853.2

def test_parse_plain_4():
    print("checking amount 63.29")
    log.warning("synthetic warning 4")
    assert parse_amount("63.29") == 63.29

def test_parse_plain_5():
    print("checking amount 94.95")
    log.warning("synthetic warning 5")
    assert parse_amount("94.95") == 94.95

def test_parse_plain_6():
    print("checking amount 702.4")
    log.warning("synthetic warning 6")
    assert parse_amount("702.4") == 702.4

def test_parse_plain_7():
    print("checking amount 123.38")
    log.warning("synthetic warning 7")
    assert parse_amount("123.38") == 123.38

def test_parse_plain_8():
    print("checking amount 479.32")
    log.warning("synthetic warning 8")
    assert parse_amount("479.32") == 479.32

def test_parse_plain_9():
    print("checking amount 763.88")
    log.warning("synthetic warning 9")
    assert parse_amount("763.88") == 763.88

def test_parse_plain_10():
    print("checking amount 76.03")
    log.warning("synthetic warning 10")
    assert parse_amount("76.03") == 76.03

def test_parse_plain_11():
    print("checking amount 665.11")
    log.warning("synthetic warning 11")
    assert parse_amount("665.11") == 665.11

def test_parse_plain_12():
    print("checking amount 281.41")
    log.warning("synthetic warning 12")
    assert parse_amount("281.41") == 281.41

def test_parse_plain_13():
    print("checking amount 49.15")
    log.warning("synthetic warning 13")
    assert parse_amount("49.15") == 49.15

def test_parse_plain_14():
    print("checking amount 112.66")
    log.warning("synthetic warning 14")
    assert parse_amount("112.66") == 112.66

def test_parse_plain_15():
    print("checking amount 568.39")
    log.warning("synthetic warning 15")
    assert parse_amount("568.39") == 568.39

def test_parse_plain_16():
    print("checking amount 548.11")
    log.warning("synthetic warning 16")
    assert parse_amount("548.11") == 548.11

def test_parse_plain_17():
    print("checking amount 91.57")
    log.warning("synthetic warning 17")
    assert parse_amount("91.57") == 91.57

def test_parse_plain_18():
    print("checking amount 315.45")
    log.warning("synthetic warning 18")
    assert parse_amount("315.45") == 315.45

def test_parse_plain_19():
    print("checking amount 118.9")
    log.warning("synthetic warning 19")
    assert parse_amount("118.9") == 118.9

def test_parse_plain_20():
    print("checking amount 722.27")
    log.warning("synthetic warning 20")
    assert parse_amount("722.27") == 722.27

def test_parse_plain_21():
    print("checking amount 556.43")
    log.warning("synthetic warning 21")
    assert parse_amount("556.43") == 556.43

def test_parse_plain_22():
    print("checking amount 77.48")
    log.warning("synthetic warning 22")
    assert parse_amount("77.48") == 77.48

def test_parse_plain_23():
    print("checking amount 741.16")
    log.warning("synthetic warning 23")
    assert parse_amount("741.16") == 741.16

def test_parse_plain_24():
    print("checking amount 162.27")
    log.warning("synthetic warning 24")
    assert parse_amount("162.27") == 162.27

def test_parse_plain_25():
    print("checking amount 292.61")
    log.warning("synthetic warning 25")
    assert parse_amount("292.61") == 292.61

def test_parse_plain_26():
    print("checking amount 826.58")
    log.warning("synthetic warning 26")
    assert parse_amount("826.58") == 826.58

def test_parse_plain_27():
    print("checking amount 822.39")
    log.warning("synthetic warning 27")
    assert parse_amount("822.39") == 822.39

def test_parse_plain_28():
    print("checking amount 764.15")
    log.warning("synthetic warning 28")
    assert parse_amount("764.15") == 764.15

def test_parse_plain_29():
    print("checking amount 81.09")
    log.warning("synthetic warning 29")
    assert parse_amount("81.09") == 81.09

def test_parse_plain_30():
    print("checking amount 756.43")
    log.warning("synthetic warning 30")
    assert parse_amount("756.43") == 756.43

def test_parse_plain_31():
    print("checking amount 767.49")
    log.warning("synthetic warning 31")
    assert parse_amount("767.49") == 767.49

def test_parse_plain_32():
    print("checking amount 519.94")
    log.warning("synthetic warning 32")
    assert parse_amount("519.94") == 519.94

def test_parse_plain_33():
    print("checking amount 65.0")
    log.warning("synthetic warning 33")
    assert parse_amount("65.0") == 65.0

def test_parse_plain_34():
    print("checking amount 289.78")
    log.warning("synthetic warning 34")
    assert parse_amount("289.78") == 289.78

def test_parse_plain_35():
    print("checking amount 61.06")
    log.warning("synthetic warning 35")
    assert parse_amount("61.06") == 61.06

def test_parse_plain_36():
    print("checking amount 729.64")
    log.warning("synthetic warning 36")
    assert parse_amount("729.64") == 729.64

def test_parse_plain_37():
    print("checking amount 174.56")
    log.warning("synthetic warning 37")
    assert parse_amount("174.56") == 174.56

def test_parse_plain_38():
    print("checking amount 379.6")
    log.warning("synthetic warning 38")
    assert parse_amount("379.6") == 379.6

def test_parse_plain_39():
    print("checking amount 549.38")
    log.warning("synthetic warning 39")
    assert parse_amount("549.38") == 549.38

def test_parse_plain_40():
    print("checking amount 189.08")
    log.warning("synthetic warning 40")
    assert parse_amount("189.08") == 189.08

def test_parse_plain_41():
    print("checking amount 708.69")
    log.warning("synthetic warning 41")
    assert parse_amount("708.69") == 708.69

def test_parse_plain_42():
    print("checking amount 154.4")
    log.warning("synthetic warning 42")
    assert parse_amount("154.4") == 154.4

def test_parse_plain_43():
    print("checking amount 748.31")
    log.warning("synthetic warning 43")
    assert parse_amount("748.31") == 748.31

def test_parse_plain_44():
    print("checking amount 404.34")
    log.warning("synthetic warning 44")
    assert parse_amount("404.34") == 404.34

def test_parse_plain_45():
    print("checking amount 734.35")
    log.warning("synthetic warning 45")
    assert parse_amount("734.35") == 734.35

def test_parse_plain_46():
    print("checking amount 893.92")
    log.warning("synthetic warning 46")
    assert parse_amount("893.92") == 893.92

def test_parse_plain_47():
    print("checking amount 236.89")
    log.warning("synthetic warning 47")
    assert parse_amount("236.89") == 236.89

def test_parse_plain_48():
    print("checking amount 135.08")
    log.warning("synthetic warning 48")
    assert parse_amount("135.08") == 135.08

def test_parse_plain_49():
    print("checking amount 762.32")
    log.warning("synthetic warning 49")
    assert parse_amount("762.32") == 762.32

def test_parse_plain_50():
    print("checking amount 748.69")
    log.warning("synthetic warning 50")
    assert parse_amount("748.69") == 748.69

def test_parse_plain_51():
    print("checking amount 837.44")
    log.warning("synthetic warning 51")
    assert parse_amount("837.44") == 837.44

def test_parse_plain_52():
    print("checking amount 246.25")
    log.warning("synthetic warning 52")
    assert parse_amount("246.25") == 246.25

def test_parse_plain_53():
    print("checking amount 488.11")
    log.warning("synthetic warning 53")
    assert parse_amount("488.11") == 488.11

def test_parse_plain_54():
    print("checking amount 127.71")
    log.warning("synthetic warning 54")
    assert parse_amount("127.71") == 127.71

def test_parse_plain_55():
    print("checking amount 717.94")
    log.warning("synthetic warning 55")
    assert parse_amount("717.94") == 717.94

def test_parse_plain_56():
    print("checking amount 933.38")
    log.warning("synthetic warning 56")
    assert parse_amount("933.38") == 933.38

def test_parse_plain_57():
    print("checking amount 82.3")
    log.warning("synthetic warning 57")
    assert parse_amount("82.3") == 82.3

def test_parse_plain_58():
    print("checking amount 739.73")
    log.warning("synthetic warning 58")
    assert parse_amount("739.73") == 739.73

def test_parse_plain_59():
    print("checking amount 78.13")
    log.warning("synthetic warning 59")
    assert parse_amount("78.13") == 78.13

def test_parse_plain_60():
    print("checking amount 811.35")
    log.warning("synthetic warning 60")
    assert parse_amount("811.35") == 811.35

def test_parse_plain_61():
    print("checking amount 269.96")
    log.warning("synthetic warning 61")
    assert parse_amount("269.96") == 269.96

def test_parse_plain_62():
    print("checking amount 650.67")
    log.warning("synthetic warning 62")
    assert parse_amount("650.67") == 650.67

def test_parse_plain_63():
    print("checking amount 891.82")
    log.warning("synthetic warning 63")
    assert parse_amount("891.82") == 891.82

def test_parse_plain_64():
    print("checking amount 696.94")
    log.warning("synthetic warning 64")
    assert parse_amount("696.94") == 696.94

def test_parse_plain_65():
    print("checking amount 560.46")
    log.warning("synthetic warning 65")
    assert parse_amount("560.46") == 560.46

def test_parse_plain_66():
    print("checking amount 411.76")
    log.warning("synthetic warning 66")
    assert parse_amount("411.76") == 411.76

def test_parse_plain_67():
    print("checking amount 610.28")
    log.warning("synthetic warning 67")
    assert parse_amount("610.28") == 610.28

def test_parse_plain_68():
    print("checking amount 767.51")
    log.warning("synthetic warning 68")
    assert parse_amount("767.51") == 767.51

def test_parse_plain_69():
    print("checking amount 594.0")
    log.warning("synthetic warning 69")
    assert parse_amount("594.0") == 594.0

def test_parse_plain_70():
    print("checking amount 473.94")
    log.warning("synthetic warning 70")
    assert parse_amount("473.94") == 473.94

def test_parse_plain_71():
    print("checking amount 392.92")
    log.warning("synthetic warning 71")
    assert parse_amount("392.92") == 392.92

def test_parse_plain_72():
    print("checking amount 325.62")
    log.warning("synthetic warning 72")
    assert parse_amount("325.62") == 325.62

def test_parse_plain_73():
    print("checking amount 235.63")
    log.warning("synthetic warning 73")
    assert parse_amount("235.63") == 235.63

def test_parse_plain_74():
    print("checking amount 916.19")
    log.warning("synthetic warning 74")
    assert parse_amount("916.19") == 916.19

def test_parse_plain_75():
    print("checking amount 319.95")
    log.warning("synthetic warning 75")
    assert parse_amount("319.95") == 319.95

def test_parse_plain_76():
    print("checking amount 107.29")
    log.warning("synthetic warning 76")
    assert parse_amount("107.29") == 107.29

def test_parse_plain_77():
    print("checking amount 752.91")
    log.warning("synthetic warning 77")
    assert parse_amount("752.91") == 752.91

def test_parse_plain_78():
    print("checking amount 393.55")
    log.warning("synthetic warning 78")
    assert parse_amount("393.55") == 393.55

def test_parse_plain_79():
    print("checking amount 688.39")
    log.warning("synthetic warning 79")
    assert parse_amount("688.39") == 688.39

def test_days_1():
    assert days_in_month(2023, 1) in (28, 30, 31)

def test_days_2():
    assert days_in_month(2023, 2) in (28, 30, 31)

def test_days_3():
    assert days_in_month(2023, 3) in (28, 30, 31)

def test_days_4():
    assert days_in_month(2023, 4) in (28, 30, 31)

def test_days_5():
    assert days_in_month(2023, 5) in (28, 30, 31)

def test_days_6():
    assert days_in_month(2023, 6) in (28, 30, 31)

def test_days_7():
    assert days_in_month(2023, 7) in (28, 30, 31)

def test_days_8():
    assert days_in_month(2023, 8) in (28, 30, 31)

def test_days_9():
    assert days_in_month(2023, 9) in (28, 30, 31)

def test_days_10():
    assert days_in_month(2023, 10) in (28, 30, 31)

def test_days_11():
    assert days_in_month(2023, 11) in (28, 30, 31)

def test_days_12():
    assert days_in_month(2023, 12) in (28, 30, 31)

def test_parse_amount_negative():
    assert parse_amount("(12.50)") == -12.5

def test_rollup_mixed():
    assert rollup(["10", "2.5", "1,000"]) == 1012.5

def test_period_days_leap_february():
    assert period_days(2024, 2) == 29
