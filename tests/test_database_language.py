from penscript import Interpreter


def test_english_database_workflow_without_sql(tmp_path):
    output = []
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=output.append)
    interpreter.run(
        f'make database be "{tmp_path / "app.db"}"\n'
        'create table users with name text, age number\n'
        'add record to users with name "Alex", age 15\n'
        'add record to users with name "Sam", age 16\n'
        'find all records in users as people\n'
        'say people'
    )
    assert interpreter.variables["people"] == [
        {"id": 1, "name": "Alex", "age": 15},
        {"id": 2, "name": "Sam", "age": 16},
    ]
    assert output and "Alex" in output[0]


def test_database_values_are_parameterized(tmp_path):
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=lambda _: None)
    interpreter.run(
        f'make database be "{tmp_path / "app.db"}"\n'
        'create table notes with content text\n'
        'add record to notes with content "hello, world"\n'
        'find all records in notes'
    )
    assert interpreter.variables["records"][0]["content"] == "hello, world"


def test_database_requires_initialization(tmp_path):
    from penscript import PenScriptError
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=lambda _: None)
    try:
        interpreter.run("find all records in users")
    except PenScriptError as error:
        assert "Create a database first" in str(error)
    else:
        raise AssertionError("Expected a helpful database setup error")
