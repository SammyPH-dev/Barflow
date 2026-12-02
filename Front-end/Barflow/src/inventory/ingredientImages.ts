import rum from "../assets/rhum.png"
import cherrySyrup from "../assets/cherry_sirup.png"
import lime from "../assets/lime.png"
import olive from "../assets/olives.png"
import grapefruit from "../assets/grapefruit.png"
import coconut_milk from "../assets/coconut_milk.png"
import cherrys from "../assets/cherrys.svg"
import lemon from "../assets/lemon.svg"
import creme from "../assets/creme.svg"
import sugar from "../assets/sugar.svg"
import mint from "../assets/mint.svg"
import orange from "../assets/orange.svg"
import fizzy_water from "../assets/fizzy_water.svg"
import tonic_water from "../assets/tonic_water.svg"
import gin from "../assets/gin.svg"
import ginger_beer from "../assets/ginger_beer.svg"
import cranberry_juice from "../assets/cranberry_juice.svg"
import lemon_juice from "../assets/lemon_juice.svg"
import lime_juice from "../assets/lime_juice.svg"
import milk from "../assets/milk.svg"
import salt from "../assets/salt.svg"
import maple_syrup from "../assets/maple_syrup.svg"
import simple_syrup from "../assets/simple_syrup.svg"
import tequila from "../assets/tequila.svg"
import triple_sec from "../assets/triple_sec.svg"
import vermouth from "../assets/vermouth.svg"
import vodka from "../assets/vodka.svg"
import whiskey from "../assets/whiskey.svg"



// The inventory service has no images: the front end shows one for the ingredients it has a picture of,
// found by the ingredient's name. The other ingredients are shown without an image.
const imagesByName: Record<string, string> = {
    "Rhum": rum,
    "Cherry syrup": cherrySyrup,
    "Lime": lime,
    "Olive": olive,
    "Grapefruit": grapefruit,
    "Milk": milk,
    "Maple Syrup": maple_syrup,
    "Simple Syrup": simple_syrup,
    "Sugar": sugar,
    "Mint": mint,
    "Orange": orange,
    "Fizzy water": fizzy_water,
    "Tonic water": tonic_water,
    "Gin": gin,
    "Ginger beer": ginger_beer,
    "Cranberry juice": cranberry_juice,
    "Lemon juice": lemon_juice,
    "Lime juice": lime_juice,
    "Salt": salt,
    "Oranges": orange,
    "Tequila": tequila,
    "Triple sec": triple_sec,
    "Vermouth": vermouth,
    "Vodka": vodka,
    "Whiskey": whiskey,
    "Coconut milk": coconut_milk,
    "Cherrys": cherrys,
    "Lemon": lemon,
    "Creme": creme
}

export function getIngredientImage(name: string): string | undefined {
    return imagesByName[name]
}
