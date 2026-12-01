"""V0: independently read a painting and adjoining transcribed text."""

from importlib.metadata import version
from iiif_prezi3 import Manifest

base = "https://example.org/demo/"
canvas = base + "canvas/leaf"


def page(role, body):
    aid = base + "annotation/" + role
    return {
        "id": base + "page/" + role,
        "type": "AnnotationPage",
        "items": [
            {
                "id": aid,
                "type": "Annotation",
                "motivation": role,
                "target": canvas,
                "body": body,
            }
        ],
    }


document = {
    "@context": "http://iiif.io/api/presentation/3/context.json",
    "id": base + "manifest.json",
    "type": "Manifest",
    "label": {"en": ["Test handlist"]},
    "items": [
        {
            "id": canvas,
            "type": "Canvas",
            "height": 10,
            "width": 20,
            "items": [
                page(
                    "painting",
                    {
                        "id": base + "leaf.png",
                        "type": "Image",
                        "format": "image/png",
                        "width": 20,
                        "height": 10,
                    },
                )
            ],
            "annotations": [
                page(
                    "supplementing",
                    {
                        "type": "TextualBody",
                        "value": "ink",
                        "language": "en",
                        "format": "text/plain",
                    },
                )
            ],
        }
    ],
}
parsed = Manifest.model_validate(document).model_dump(
    mode="json", by_alias=True, exclude_none=True
)
assert parsed["items"][0]["annotations"][0]["items"][0]["body"]["value"] == "ink"
print(
    "iiif-prezi3",
    version("iiif-prezi3"),
    "canvas",
    parsed["items"][0]["id"],
    "annotation:",
    parsed["items"][0]["annotations"][0]["items"][0]["motivation"],
)
