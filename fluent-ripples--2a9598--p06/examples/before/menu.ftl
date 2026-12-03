navigation =
    .label = { $compact ->
        [yes] Home
       *[no] Visit { -product }
    }
    .accesskey = H
account = { -legacy }
category = { -product.category ->
    [platform] Platform
   *[service] Service
    }
