"""Config flow for DIVERA 24/7."""
from __future__ import annotations

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    BASE_URL,
    CONF_ACCESS_KEY,
    CONF_ACTIVE_MINUTES,
    CONF_UCR_ID,
    CONF_UCR_NAME,
    DEFAULT_ACTIVE_MINUTES,
    DOMAIN,
    JWT_URL,
)


ACCESS_KEY_SCHEMA = vol.Schema({
    vol.Required(CONF_ACCESS_KEY): TextSelector(
        TextSelectorConfig(type=TextSelectorType.PASSWORD)
    ),
})


def _timeout_schema(default: int = DEFAULT_ACTIVE_MINUTES) -> vol.Schema:
    return vol.Schema({
        vol.Required(CONF_ACTIVE_MINUTES, default=default): vol.All(
            vol.Coerce(int), vol.Range(min=1)
        ),
    })


class DiveraConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for DIVERA 24/7."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return DiveraOptionsFlow()

    def __init__(self) -> None:
        self._access_key: str = ""
        self._ucr_options: dict[str, str] = {}  # ucr_id -> display name

    async def async_step_user(self, user_input=None) -> FlowResult:
        """Step 1: collect and validate the access key."""
        errors: dict[str, str] = {}

        if user_input is not None:
            access_key = user_input[CONF_ACCESS_KEY].strip()
            ucr_options, error = await self._fetch_ucr(access_key)

            if error:
                errors["base"] = error
            else:
                self._access_key = access_key
                self._ucr_options = ucr_options
                return await self.async_step_select_ucr()

        return self.async_show_form(
            step_id="user",
            data_schema=ACCESS_KEY_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(self, entry_data) -> FlowResult:
        """Ask for a replacement key for the existing entry."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None) -> FlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            access_key = user_input[CONF_ACCESS_KEY].strip()
            units, error = await self._fetch_ucr(access_key)
            unit_id = str(entry.data.get(CONF_UCR_ID, "0"))
            if error:
                errors["base"] = error
            elif unit_id != "0" and unit_id not in units:
                errors["base"] = "wrong_unit"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_ACCESS_KEY: access_key}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=ACCESS_KEY_SCHEMA,
            description_placeholders={"name": entry.title},
            errors=errors,
        )

    async def async_step_select_ucr(self, user_input=None) -> FlowResult:
        """Step 2: let the user pick a unit (UCR)."""
        errors: dict[str, str] = {}

        if user_input is not None:
            ucr_id = user_input[CONF_UCR_ID]
            ucr_name = self._ucr_options.get(ucr_id, ucr_id)

            await self.async_set_unique_id(ucr_id)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=f"DIVERA – {ucr_name}",
                data={
                    CONF_ACCESS_KEY: self._access_key,
                    CONF_UCR_ID: ucr_id,
                    CONF_UCR_NAME: ucr_name,
                },
                options={CONF_ACTIVE_MINUTES: user_input[CONF_ACTIVE_MINUTES]},
            )

        if not self._ucr_options:
            return self.async_abort(reason="no_units")

        ucr_selector = SelectSelector(
            SelectSelectorConfig(
                options=[
                    {"value": uid, "label": name}
                    for uid, name in self._ucr_options.items()
                ],
                mode=SelectSelectorMode.LIST,
            )
        )

        return self.async_show_form(
            step_id="select_ucr",
            data_schema=_timeout_schema().extend({vol.Required(CONF_UCR_ID): ucr_selector}),
            errors=errors,
        )

    async def _fetch_ucr(self, access_key: str) -> tuple[dict[str, str], str | None]:
        """Access Key validieren: JWT holen und UCR-Einheiten zurückgeben."""
        # Schritt 1: JWT holen – das validiert gleichzeitig den Access Key
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    JWT_URL,
                    params={"accesskey": access_key},
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status in (401, 403):
                        return {}, "invalid_auth"
                    if resp.status != 200:
                        return {}, "cannot_connect"
        except (aiohttp.ClientError, TimeoutError):
            return {}, "cannot_connect"

        # Schritt 2: Einheitenliste per pull/all laden
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    BASE_URL,
                    params={"accesskey": access_key},
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status in (401, 403):
                        return {}, "invalid_auth"
                    if resp.status != 200:
                        return {}, "cannot_connect"
                    payload = await resp.json()
        except (aiohttp.ClientError, TimeoutError, ValueError):
            return {}, "cannot_connect"

        if (
            not isinstance(payload, dict)
            or payload.get("success") is False
            or not isinstance(payload.get("data"), dict)
        ):
            return {}, "cannot_connect"
        ucr_raw = payload["data"].get("ucr", {})
        if isinstance(ucr_raw, list):
            if any(not isinstance(unit, dict) or unit.get("id") is None for unit in ucr_raw):
                return {}, "cannot_connect"
            ucr_raw = {str(unit["id"]): unit for unit in ucr_raw}
        if not isinstance(ucr_raw, dict):
            return {}, "cannot_connect"
        if not ucr_raw:
            # No units found – still valid key; create a single unnamed entry
            return {"0": "Standard"}, None

        options: dict[str, str] = {}
        for ucr_id, ucr_data in ucr_raw.items():
            if not isinstance(ucr_data, dict):
                return {}, "cannot_connect"
            name = ucr_data.get("name") or ucr_data.get("shortname") or str(ucr_id)
            options[str(ucr_id)] = name

        return options, None


class DiveraOptionsFlow(config_entries.OptionsFlowWithReload):
    """Allow existing installations to configure the activity timeout."""

    async def async_step_init(self, user_input=None) -> FlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=_timeout_schema(
                self.config_entry.options.get(CONF_ACTIVE_MINUTES, DEFAULT_ACTIVE_MINUTES)
            ),
        )
