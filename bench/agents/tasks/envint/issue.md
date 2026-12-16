`APP_TIMEOUT=soon` makes `Settings().get("timeout")` fail with
`ValueError: invalid literal for int() with base 10: 'soon'`, which does not say which setting is
wrong. Integer settings read from the environment should raise `SettingsError` with the message
`Invalid value for environment variable APP_TIMEOUT: 'soon'`. Boolean settings keep coercing
unknown values to `False`.
