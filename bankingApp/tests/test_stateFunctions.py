from functions_folder.stateFunctions import debtState, normalState, savingsState, targetState


def test_debt_state_puts_70_percent_toward_debt(capsys):
    debtState(1000, 2000)
    out = capsys.readouterr().out

    assert "Pay this amount towards your debt: 700.0$" in out
    assert "Debt leftover after payment: 1300.0$" in out


def test_debt_state_never_pays_more_than_owed(capsys):
    debtState(1000, 250)
    out = capsys.readouterr().out

    assert "Pay this amount towards your debt: 250$" in out
    assert "No debt leftover!" in out


def test_savings_state_split(capsys):
    savingsState(80)
    out = capsys.readouterr().out

    assert "savings: 32.0$" in out
    assert "pleasure: 8.0$" in out
    assert "bank: 40.0$" in out


def test_normal_state_split(capsys):
    normalState(1000)
    out = capsys.readouterr().out

    assert "savings: 500.0$" in out
    assert "pleasure: 250.0$" in out
    assert "leftover: 250.0$" in out


def test_target_state_split(capsys):
    targetState(1000)
    out = capsys.readouterr().out

    assert "savings: 400.0$" in out
    assert "pleasure: 200.0$" in out
    assert "leftover: 400.0$" in out
