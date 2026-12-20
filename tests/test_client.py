import pytest
from conftest import KEYS

from turboai.client import APIError, TurboaiClient


@pytest.mark.parametrize("role", list(KEYS))
def test_me_returns_the_role_of_the_key(client, role):
    assert TurboaiClient(api_key=KEYS[role], http=client).me() == role


def test_wrong_key_raises_apierror(client):
    with pytest.raises(APIError) as e:
        TurboaiClient(api_key="faux", http=client).me()
    assert e.value.code == 401


def test_predict_and_roles_through_client(client):
    c = TurboaiClient(api_key=KEYS["technicien"], http=client)
    res = c.predict(client.body["unit"], client.body["cycle"], client.body["features"])
    assert res["mode"] in {"sain", "HPT", "HPT+LPT"}
    with pytest.raises(APIError) as e:
        c.fleet()
    assert e.value.code == 403
    boss = TurboaiClient(api_key=KEYS["responsable"], http=client)
    assert len(boss.fleet(30)) == 3
    assert boss.decide(14, 30, "surveiller", "RAS") == {"saved": True}


def test_reindex_uses_a_long_timeout():
    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"morceaux": 80, "phrases_retirees": 1}

    class HTTP:
        def request(self, method, path, **kwargs):
            assert (method, path) == ("POST", "/v1/reindex")
            assert kwargs["timeout"] == 180
            return Response()

    result = TurboaiClient(api_key="admin", http=HTTP()).reindex()

    assert result == {"morceaux": 80, "phrases_retirees": 1}


def test_question_uses_a_long_timeout():
    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"reponse": "ok", "sources": []}

    class HTTP:
        def request(self, method, path, **kwargs):
            assert (method, path) == ("POST", "/v1/question")
            assert kwargs["timeout"] == 360
            return Response()

    result = TurboaiClient(api_key="technicien", http=HTTP()).question("Question de test")

    assert result == {"reponse": "ok", "sources": []}
