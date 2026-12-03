from penscript import Interpreter, PenScriptError


def run_code(source, tmp_path):
    output = []
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=output.append)
    interpreter.run(source)
    return output, interpreter


def test_variables_math_and_output(tmp_path):
    output, interpreter = run_code('make total be 4 + 5\nsay total', tmp_path)
    assert output == ["9"]
    assert interpreter.variables["total"] == 9


def test_if_otherwise_and_english_comparison(tmp_path):
    output, _ = run_code(
        'make age be 12\nif age is more than 10\n    say "big"\notherwise\n    say "small"\nend',
        tmp_path,
    )
    assert output == ["big"]


def test_repeat_and_add(tmp_path):
    output, interpreter = run_code(
        'make score be 0\nrepeat 3 times\n    add 2 to score\nend\nsay score',
        tmp_path,
    )
    assert output == ["6"]
    assert interpreter.variables["score"] == 6


def test_teach_and_call(tmp_path):
    output, _ = run_code(
        'teach greet person\n    say "Hi " + person\nend\ngreet "Sam"',
        tmp_path,
    )
    assert output == ["Hi Sam"]


def test_saved_memory_survives_new_interpreter(tmp_path):
    path = tmp_path / "memory.json"
    Interpreter(memory_file=path, output=lambda _: None).run('remember favorite be "blue"')
    output = []
    Interpreter(memory_file=path, output=output.append).run('say recall favorite')
    assert output == ["blue"]


def test_unknown_variable_has_helpful_error(tmp_path):
    try:
        run_code("say missing", tmp_path)
    except PenScriptError as error:
        assert "hasn't been created yet" in str(error)
    else:
        raise AssertionError("Expected PenScriptError")


def test_repeat_has_safety_limit(tmp_path):
    try:
        run_code("repeat 10001 times\n    say \"no\"\nend", tmp_path)
    except PenScriptError as error:
        assert "10,000" in str(error)
    else:
        raise AssertionError("Expected PenScriptError")



def test_english_backend_routes_register_and_respond(tmp_path):
    from penscript import Interpreter

    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=lambda _: None)
    interpreter.run(
        'make app be a web server\n'
        'when someone visits "/health"\n'
        '    send "healthy"\n'
        'end'
    )
    assert interpreter.web_app is not None
    assert interpreter.web_app.routes[("GET", "/health")](None) == "healthy"


def test_send_outside_route_is_helpful(tmp_path):
    try:
        run_code('send "hello"', tmp_path)
    except PenScriptError as error:
        assert "inside a web route" in str(error)
    else:
        raise AssertionError("Expected send outside a route to fail")



def test_english_post_route_receives_json_request(tmp_path):
    interpreter = Interpreter(memory_file=tmp_path / "memory.json", output=lambda _: None)
    interpreter.run(
        'make app be a web server\n'
        'when someone sends data to "/echo"\n'
        '    send json request\n'
        'end'
    )
    callback = interpreter.web_app.routes[("POST", "/echo")]
    assert callback({"message": "hello"}) == '{"message": "hello"}'
