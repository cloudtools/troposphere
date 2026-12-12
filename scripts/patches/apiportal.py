patches = [
    # ProductApiPage.DisplayContent collides with ProductPage.DisplayContent;
    # give the ProductApiPage type a unique name.
    {
        "op": "move",
        "from": "/PropertyTypes/AWS::APIPortal::ProductApiPage.DisplayContent",
        "path": "/PropertyTypes/AWS::APIPortal::ProductApiPage.ProductApiPageDisplayContent",
    },
    {
        "op": "replace",
        "path": "/ResourceTypes/AWS::APIPortal::ProductApiPage/Properties/DisplayContent/Type",
        "value": "ProductApiPageDisplayContent",
    },
]
