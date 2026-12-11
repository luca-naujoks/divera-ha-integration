import asyncio
from types import SimpleNamespace
import unittest

import homeassistant

from custom_components.divera.config_flow import (
    DiveraConfigFlow,
    DiveraOptionsFlow,
)
from custom_components.divera.const import (
    CONF_ACTIVE_MINUTES,
    CONF_UCR_ID,
    CONF_UCR_NAME,
)


class _TestableConfigFlow(DiveraConfigFlow):
    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    async def async_set_unique_id(self, unique_id):
        return None

    def _abort_if_unique_id_configured(self):
        return None

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}


class _TestableOptionsFlow(DiveraOptionsFlow):
    def __init__(self, options):
        self._config_entry = SimpleNamespace(options=options)

    @property
    def config_entry(self):
        return self._config_entry

    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}


class ConfigFlowDurationTests(unittest.TestCase):
    def test_select_unit_form_defaults_to_sixty_minutes(self):
        flow = _TestableConfigFlow()
        flow._ucr_options = {"7": "Unit"}

        form = asyncio.run(flow.async_step_select_ucr())
        self.assertEqual(set(form["data_schema"].schema), {CONF_UCR_ID, CONF_ACTIVE_MINUTES})
        self.assertEqual(
            form["data_schema"]({CONF_UCR_ID: "7"}),
            {CONF_UCR_ID: "7", CONF_ACTIVE_MINUTES: 60},
        )

    def test_setup_saves_unit_and_duration(self):
        flow = _TestableConfigFlow()
        flow._ucr_options = {"7": "Unit"}

        result = asyncio.run(
            flow.async_step_select_ucr({CONF_UCR_ID: "7", CONF_ACTIVE_MINUTES: 45})
        )

        self.assertEqual(result["data"][CONF_UCR_ID], "7")
        self.assertEqual(result["data"][CONF_UCR_NAME], "Unit")
        self.assertEqual(result["options"], {CONF_ACTIVE_MINUTES: 45})

    def test_saving_existing_options_drops_legacy_postal_code(self):
        flow = _TestableOptionsFlow({CONF_ACTIVE_MINUTES: 30, "local_plz": "01234"})

        form = asyncio.run(flow.async_step_init())
        schema = form["data_schema"]
        self.assertEqual(set(schema.schema), {CONF_ACTIVE_MINUTES})
        self.assertEqual(schema({}), {CONF_ACTIVE_MINUTES: 30})
        updated = asyncio.run(flow.async_step_init(schema({CONF_ACTIVE_MINUTES: 40})))
        self.assertEqual(updated["data"], {CONF_ACTIVE_MINUTES: 40})
