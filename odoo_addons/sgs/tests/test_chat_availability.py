from unittest.mock import Mock, patch

from odoo.exceptions import AccessError
from odoo.tests.common import TransactionCase

from ..models import ir_http


@patch.dict("os.environ", SGS_CHAT_API_ENABLED="1", SGS_AI_MODE="demo")
class TestChatAvailability(TransactionCase):
    def test_off_by_default(self):
        with patch.object(ir_http, "os", getenv=Mock(return_value=None)):
            self.assertFalse(ir_http._chat_api_ready(self.env))

    def test_missing_backend_or_permission(self):
        env = Mock()
        env.__contains__ = Mock(return_value=True)
        controller = "odoo.addons.sgs.controllers.chat_controller"
        with patch.object(ir_http, "os", getenv=Mock(return_value="1")), \
                patch.object(ir_http, "sys", modules={controller: object()}), \
                patch.object(ir_http, "find_spec", side_effect=[object(), None]):
            self.assertFalse(ir_http._chat_api_ready(env))
            env.user._sgs_check_chat_access.side_effect = AccessError("Denied")
            self.assertFalse(ir_http._chat_api_ready(env))

    def test_enabled_with_all_components(self):
        env = Mock()
        env.__contains__ = Mock(return_value=True)
        controller = "odoo.addons.sgs.controllers.chat_controller"
        with patch.object(ir_http, "os", getenv=Mock(return_value="1")), \
                patch.object(ir_http, "sys", modules={controller: object()}), \
                patch.object(ir_http, "find_spec", return_value=object()):
            self.assertTrue(ir_http._chat_api_ready(env))
            env.__contains__.return_value = False
            self.assertFalse(ir_http._chat_api_ready(env))
