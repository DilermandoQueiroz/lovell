`compile_query("!(~s)")` raises `QueryError: unknown filter '~s)'`, and so does
`compile_query("(~m GET)")`. A closing bracket directly after a filter or its value should end it,
as it does when a space comes first: `"!( ~s )"` already works.
