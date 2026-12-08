from csvline import parse_csv_line


def test_escaped_quotes_empty_fields_and_trailing_comma():
    assert parse_csv_line('"he said ""hi"""') == ['he said "hi"']
    assert parse_csv_line("a,,c") == ["a", "", "c"]
    assert parse_csv_line("a,") == ["a", ""]
    assert parse_csv_line(" a , b ") == [" a ", " b "]
