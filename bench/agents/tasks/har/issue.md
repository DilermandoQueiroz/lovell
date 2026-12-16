Exporting a captured `POST` whose body was not kept (`Request.content is None`, as for streamed
requests) crashes with `AttributeError: 'NoneType' object has no attribute 'decode'`. A request
whose payload is unavailable should be exported without `postData`; everything else in the entry
stays as it is.
