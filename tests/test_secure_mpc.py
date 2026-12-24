import pytest
from ai_engine.privacy.privacy_demo import secure_multiparty_demo


@pytest.mark.implemented
def test_secure_mpc_demo_result():
    result = secure_multiparty_demo(125, 300)
    assert result["result"] == 425
    assert "demonstration" in result["explanation"]
