"""Reauthentication through the DIVERA config flow and coordinator."""

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from homeassistant.exceptions import ConfigEntryAuthFailed

from custom_components.divera.config_flow import DiveraConfigFlow
from custom_components.divera.const import CONF_ACCESS_KEY, CONF_UCR_ID
from custom_components.divera.coordinator import DiveraCoordinator


def response(status, payload=None):
    context = MagicMock()
    context.__aenter__.return_value = SimpleNamespace(
        status=status, json=AsyncMock(return_value=payload)
    )
    return context


class ReauthTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.entry = SimpleNamespace(
            entry_id="test-entry",
            title="DIVERA – Unit",
            data={CONF_UCR_ID: "7", CONF_ACCESS_KEY: "old"},
            update_listeners=[],
        )
        self.flow = DiveraConfigFlow()
        self.flow.context = {"source": "reauth", "entry_id": self.entry.entry_id}
        self.entries = Mock()
        self.entries.async_get_known_entry.return_value = self.entry
        self.flow.hass = SimpleNamespace(config_entries=self.entries)
        self.get = Mock()
        session = SimpleNamespace(get=self.get)
        for module in ("config_flow", "coordinator"):
            self.enterContext(patch(
                f"custom_components.divera.{module}.async_get_clientsession",
                return_value=session,
            ))

    async def test_start_prompts_without_submitting_stored_key(self):
        form = await self.flow.async_step_reauth(self.entry.data)
        self.assertEqual(form["step_id"], "reauth_confirm")
        self.assertEqual(set(form["data_schema"].schema), {CONF_ACCESS_KEY})
        self.get.assert_not_called()

    async def test_matching_unit_updates_existing_entry_and_reloads_once(self):
        self.get.side_effect = [
            response(200), response(200, {"data": {"ucr": [{"id": 7, "name": "Unit"}]}})
        ]
        result = await self.flow.async_step_reauth_confirm({CONF_ACCESS_KEY: " new "})
        self.assertEqual(result["reason"], "reauth_successful")
        update = self.entries.async_update_entry.call_args.kwargs
        self.assertIs(update["entry"], self.entry)
        self.assertEqual(update["data"], self.entry.data | {CONF_ACCESS_KEY: "new"})
        self.entries.async_schedule_reload.assert_called_once_with(self.entry.entry_id)

    async def test_rejected_keys_and_connection_errors_allow_retry(self):
        for responses, error in [
            ([response(401)], "invalid_auth"),
            ([response(200), response(403)], "invalid_auth"),
            ([TimeoutError()], "cannot_connect"),
            ([response(200), TimeoutError()], "cannot_connect"),
            ([response(503)], "cannot_connect"),
            ([response(200), response(200, {"data": {"ucr": {"8": {}}}})], "wrong_unit"),
        ]:
            with self.subTest(error=error, responses=responses):
                self.get.side_effect = responses
                result = await self.flow.async_step_reauth_confirm({CONF_ACCESS_KEY: "new"})
                self.assertEqual(result["step_id"], "reauth_confirm")
                self.assertEqual(result["errors"], {"base": error})
                self.entries.async_update_entry.assert_not_called()
                self.entries.async_schedule_reload.assert_not_called()

    async def test_legacy_default_unit_can_renew_key(self):
        self.entry.data[CONF_UCR_ID] = "0"
        self.get.side_effect = [response(200), response(200, {"data": {"ucr": {}}})]
        result = await self.flow.async_step_reauth_confirm({CONF_ACCESS_KEY: "new"})
        self.assertEqual(result["reason"], "reauth_successful")

    async def test_rest_rejection_signals_auth_failure_to_home_assistant(self):
        coordinator = Mock(spec=DiveraCoordinator)
        coordinator.hass = self.flow.hass
        coordinator.access_key = "expired"
        coordinator.ucr_id = "7"
        self.get.return_value = response(403)
        with self.assertRaises(ConfigEntryAuthFailed):
            await DiveraCoordinator._async_update_data(coordinator)

    async def test_websocket_jwt_rejection_starts_reauth(self):
        coordinator = Mock(spec=DiveraCoordinator)
        coordinator.hass = self.flow.hass
        coordinator.access_key = "expired"
        coordinator.config_entry = Mock()
        coordinator._ws_run_once.side_effect = DiveraCoordinator._ws_run_once.__get__(coordinator)
        coordinator.async_fetch_jwt.side_effect = DiveraCoordinator.async_fetch_jwt.__get__(coordinator)
        self.get.return_value = response(403)
        async with asyncio.timeout(1):
            await DiveraCoordinator._ws_loop(coordinator)
        coordinator.config_entry.async_start_reauth.assert_called_once_with(coordinator.hass)
        coordinator._ws_run_once.assert_awaited_once()
