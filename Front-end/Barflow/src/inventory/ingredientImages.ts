import rum from "../assets/rhum.png"
import cherrySyrup from "../assets/cherry_sirup.png"
import lime from "../assets/lime.png"

// The inventory service has no images: the front end shows one for the ingredients it has a picture of,
// found by the ingredient's name. The other ingredients are shown without an image.
const imagesByName: Record<string, string> = {
    "Rhum": rum,
    "Sirop de cerise": cherrySyrup,
    "Lime": lime,
}

export function getIngredientImage(name: string): string | undefined {
    return imagesByName[name]
}
