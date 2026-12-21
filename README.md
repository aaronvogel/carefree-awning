# Carefree BT12 Awning

This is a Home Assistant custom integration for the Carefree BT12 awning controller. It connects over Bluetooth Low Energy, directly or through an ESPHome Bluetooth proxy.

The integration gives a cover entity for the awning, plus sensors for voltage, motor current, cycle count and the status flags.

## Install

1. In Home Assistant, open **Settings > Marketplace**.
2. Add `aaronvogel/carefree-awning` as a custom repository, type **Integration**.
3. Download **Carefree BT12 Awning**.
4. Restart Home Assistant.
5. Home Assistant finds the BT12 by Bluetooth. Accept the discovered device in **Settings > Devices & services**.

The integration icon is in `custom_components/carefree_bt12/brand/`. Home Assistant 2026.3 and later show it.

## Documentation

The protocol notes are in Outline: https://outline.campvogel.com/doc/carefree-awning-3WD1YvNL9M
