A repository configured without a url, as in `{"repositories": {"internal": {}}}`, crashes every
authentication lookup with `AttributeError: 'NoneType' object has no attribute 'rstrip'`. The
authenticator should raise `AuthError` with the message
``The repository 'internal' is missing a url. Set it with `app config repositories.internal <url>`.``
The same applies to an empty url.
