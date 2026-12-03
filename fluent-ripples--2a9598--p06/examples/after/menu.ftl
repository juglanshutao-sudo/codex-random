navigation =
    .label = { $compact ->
        [yes] Start
       *[no] Visit { -product }
    }
    .accesskey = H
account = { -member }
category = { -product.category ->
    [platform] Platform
   *[service] Service
    }
