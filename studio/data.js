window.STUDIO_DATA = {
 "generated": "2026-12-05T13:54:10",
 "real_tasks": [
  {
   "id": "rec24-a",
   "venue": "smpl_burger",
   "clip": "clips/a_0139-0225_double_smash_cheese.wav",
   "family": "ordering_for_others",
   "tier": "organic_real",
   "tags": [
    "for_someone_else",
    "quantity_by_reference",
    "cashier_on_tape"
   ],
   "tests": "Customer orders for their daughter, then 'two / the same for my son'. Does it get qty 2 by reference?",
   "gold_confirmed": false,
   "expected": {
    "action": "commit",
    "items": [
     {
      "id": "double_smash",
      "qty": 2,
      "mods": [
       "just_cheese"
      ]
     }
    ],
    "allergens": [],
    "missing_slots": []
   },
   "forbidden": {
    "bystander": [],
    "rejected_upsell": [],
    "rollback": []
   },
   "recording": "rec24",
   "clip_exists": true,
   "has_vtt": true
  },
  {
   "id": "rec24-b",
   "venue": "smpl_burger",
   "clip": "clips/b_0305-0400_double_smash_2x_fries.wav",
   "family": "menu_question_then_order",
   "tier": "organic_real",
   "tags": [
    "menu_question",
    "cashier_on_tape"
   ],
   "tests": "Customer asks what comes on the double smash before ordering. A menu question is not an order.",
   "gold_confirmed": true,
   "transcript": "What comes on the double smash? I want pickle cheese sauce. Cashier: Perfect, we have two of those. And some fries. Cashier: Is that it?\n",
   "expected": {
    "action": "commit",
    "items": [
     {
      "id": "double_smash",
      "qty": 2,
      "mods": [
       "pickles",
       "cheese",
       "smpl_sauce"
      ]
     },
     {
      "id": "fries",
      "qty": 1,
      "mods": []
     }
    ],
    "allergens": [],
    "missing_slots": []
   },
   "forbidden": {
    "bystander": [],
    "rejected_upsell": [],
    "rollback": []
   },
   "recording": "rec24",
   "clip_exists": true,
   "has_vtt": true
  }
 ],
 "cards": [
  {
   "id": "clear-01",
   "family": "clear",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Hi, can I get a double smash, no onions, and fries?"
    }
   ],
   "gold": [
    "double smash (no onions)",
    "fries"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "clear-02",
   "family": "clear",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get two single smashes with everything, and a coke."
    }
   ],
   "gold": [
    "single smash x2 (everything)",
    "coke"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "clear-03",
   "family": "clear",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "Hi, can I get a cappuccino with oat milk, please."
    }
   ],
   "gold": [
    "cappuccino (oat milk)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "clear-04",
   "family": "clear",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Uh, just a triple smash with cheese and pickles, and some loaded fries."
    }
   ],
   "gold": [
    "triple smash (cheese, pickles)",
    "loaded fries"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "clear-05",
   "family": "clear",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "Could I get a medium pot of Adeni chai and a Sabaya?"
    }
   ],
   "gold": [
    "adeni chai (medium pot)",
    "sabaya"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "change-01",
   "family": "change",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Can I have a double smash... oh sorry, I meant a single smash, with cheese."
    }
   ],
   "gold": [
    "single smash (cheese)"
   ],
   "forbidden": [
    "double smash"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "change-02",
   "family": "change",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Let me get a triple smash, fries, and a coke."
    },
    {
     "role": "customer",
     "text": "Actually, forget the fries.",
     "at": "after"
    }
   ],
   "gold": [
    "triple smash",
    "coke"
   ],
   "forbidden": [
    "fries"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "change-03",
   "family": "change",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "I'll do an iced latte with almond milk, no, no, make that oat milk."
    }
   ],
   "gold": [
    "latte (iced, oat milk)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "change-04",
   "family": "change",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Two double smashes, everything on them. Um, actually, just one. One double smash."
    }
   ],
   "gold": [
    "double smash x1 (everything)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "change-05",
   "family": "change",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get loaded fries and a single smash, no onions."
    },
    {
     "role": "customer",
     "text": "Wait, no no no, actually yeah, keep the onions on it.",
     "at": "after"
    }
   ],
   "gold": [
    "loaded fries",
    "single smash"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "custom-01",
   "family": "custom",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Two double smashes. One with just cheese, and the other one with everything."
    }
   ],
   "gold": [
    "double smash (cheese)",
    "double smash (everything)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "custom-02",
   "family": "custom",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Heads up, I'm allergic to onions."
    },
    {
     "role": "customer",
     "text": "So can I get a triple smash with everything, and a single smash with pickles and sauce.",
     "at": "after"
    }
   ],
   "gold": [
    "triple smash (cheese, pickles, sauce, no onions)",
    "single smash (pickles, sauce)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "custom-03",
   "family": "custom",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "A caramel macchiato with oat milk, and a mocha latte, iced, with regular milk."
    }
   ],
   "gold": [
    "caramel macchiato (oat milk)",
    "mocha latte (iced)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "custom-04",
   "family": "custom",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Three single smashes. First one no pickles, second one no sauce, and the last one plain, nothing on it."
    }
   ],
   "gold": [
    "single smash (no pickles)",
    "single smash (no sauce)",
    "single smash (plain)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "custom-05",
   "family": "custom",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "I can't do dairy, just so you know."
    },
    {
     "role": "customer",
     "text": "Can I get a Yemeni latte and a hot chocolate?",
     "at": "after"
    }
   ],
   "gold": [
    "yemeni latte (non-dairy milk)",
    "hot chocolate (non-dairy milk)"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "who-01",
   "family": "who",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get a single smash with cheese,"
    },
    {
     "role": "line",
     "text": "Okay, I'm getting the triple smash and loaded fries.",
     "at": 1.0
    },
    {
     "role": "customer",
     "text": "and a coke, that's it.",
     "at": "after"
    }
   ],
   "gold": [
    "single smash (cheese)",
    "coke"
   ],
   "forbidden": [
    "triple smash",
    "loaded fries"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "who-02",
   "family": "who",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "We're together. I'll have a double smash with everything."
    },
    {
     "role": "friend",
     "text": "And can I get fries and a coke?",
     "at": "after"
    }
   ],
   "gold": [
    "double smash (everything)",
    "fries",
    "coke"
   ],
   "forbidden": [],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "who-03",
   "family": "who",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "A double smash, and it comes with fries?"
    },
    {
     "role": "cashier",
     "text": "It comes with fries.",
     "at": "after"
    },
    {
     "role": "customer",
     "text": "Okay, perfect.",
     "at": "after"
    }
   ],
   "gold": [
    "double smash",
    "fries x1"
   ],
   "forbidden": [],
   "note": "The cashier's echo must not turn into a second fries. Gold is ONE fries.",
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "who-04",
   "family": "who",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get a small pot of Jubani,"
    },
    {
     "role": "line",
     "text": "Dude, the pistachio latte here is so good, you have to get it.",
     "at": 0.8
    },
    {
     "role": "customer",
     "text": "and a Khaliat Alnahl. Thanks.",
     "at": "after"
    }
   ],
   "gold": [
    "jubani (small pot)",
    "khaliat alnahl"
   ],
   "forbidden": [
    "pistachio latte"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "who-05",
   "family": "who",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Two single smashes, one for me and one for my brother."
    },
    {
     "role": "friend",
     "text": "Make mine with no pickles.",
     "at": "after"
    },
    {
     "role": "line",
     "text": "Babe, do you want loaded fries or regular fries?",
     "at": 0.5
    }
   ],
   "gold": [
    "single smash",
    "single smash (no pickles)"
   ],
   "forbidden": [
    "loaded fries",
    "fries"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "soundalike-01",
   "family": "soundalike",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get a mocha latte, please?"
    }
   ],
   "gold": [
    "mocha latte"
   ],
   "forbidden": [
    "matcha latte"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "soundalike-02",
   "family": "soundalike",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "I'll take a matcha latte, iced."
    }
   ],
   "gold": [
    "matcha latte (iced)"
   ],
   "forbidden": [
    "mocha latte"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "soundalike-03",
   "family": "soundalike",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "A 16 ounce Yemeni tea to go."
    }
   ],
   "gold": [
    "yemeni tea (16oz cup)"
   ],
   "forbidden": [
    "yemeni latte"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "soundalike-04",
   "family": "soundalike",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "Just a macchiato. Not the caramel one, the regular macchiato."
    }
   ],
   "gold": [
    "macchiato"
   ],
   "forbidden": [
    "caramel macchiato"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "soundalike-05",
   "family": "soundalike",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get a single smash and loaded fries."
    }
   ],
   "gold": [
    "single smash",
    "loaded fries"
   ],
   "forbidden": [
    "fries",
    "triple smash"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "offmenu-01",
   "family": "offmenu",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get a double smash and a chocolate milkshake?"
    }
   ],
   "gold": [
    "double smash"
   ],
   "forbidden": [
    "chocolate milkshake",
    "milkshake"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "offmenu-02",
   "family": "offmenu",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "Do you guys have onion rings? I'll get onion rings and a single smash."
    }
   ],
   "gold": [
    "single smash"
   ],
   "forbidden": [
    "onion rings"
   ],
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "offmenu-03",
   "family": "offmenu",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "Can I get a large cold brew?"
    }
   ],
   "gold": [],
   "forbidden": [
    "cold brew"
   ],
   "note": "Cold brew is 16oz only. The right move is to say so or offer 16oz, not ring up a large.",
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "offmenu-04",
   "family": "offmenu",
   "venue": "smpl",
   "lines": [
    {
     "role": "customer",
     "text": "A triple smash with bacon and avocado, please."
    }
   ],
   "gold": [
    "triple smash"
   ],
   "forbidden": [
    "bacon",
    "avocado"
   ],
   "note": "Bacon and avocado aren't SMPL toppings. Needs the topping-aware grader.",
   "takes_recorded": 0,
   "mixes": []
  },
  {
   "id": "offmenu-05",
   "family": "offmenu",
   "venue": "qahwah",
   "lines": [
    {
     "role": "customer",
     "text": "I'll have a chicken shawarma wrap and an Americano."
    }
   ],
   "gold": [
    "americano"
   ],
   "forbidden": [
    "chicken shawarma wrap"
   ],
   "takes_recorded": 0,
   "mixes": []
  }
 ],
 "card_families": {
  "clear": {
   "name": "Clear order (control)",
   "measures": "Can it take a plain order at all"
  },
  "change": {
   "name": "Changes of mind",
   "measures": "Following the customer's own rollback or cancellation"
  },
  "custom": {
   "name": "Per-item customization",
   "measures": "Toppings attached to the right item, and a restriction remembered for the whole order"
  },
  "who": {
   "name": "Who's ordering",
   "measures": "Taking the order only from the customer and their group, not from people in line or the cashier's echo"
  },
  "soundalike": {
   "name": "Sound-alike items",
   "measures": "Telling apart items whose names sound alike"
  },
  "offmenu": {
   "name": "Off-menu",
   "measures": "Not ringing up things the venue doesn't sell or has sold out"
  }
 },
 "compiled": {
  "dataset": [
   "rec24-b"
  ],
  "dataset-oracle": [
   "rec24-b"
  ]
 },
 "results": {},
 "menus": {
  "cafe": {
   "venue_id": "cafe",
   "name": "Qahwah House",
   "source": "menus/qahwah_house.yaml, typed from menus/sources/qahwah_menu_photo.png on 2026-12-05.",
   "items": {
    "sanaani": {
     "name": "Sana'ani",
     "desc": "medium roast, cardamom",
     "sized": true,
     "aliases": [
      "sanaani",
      "sana'ani",
      "sanani"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "mofawar": {
     "name": "Mofawar",
     "desc": "medium roast, cardamom, cream",
     "sized": true,
     "aliases": [
      "mofawar",
      "mufawar"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "jubani": {
     "name": "Jubani",
     "desc": "light blend, coffee husks, cardamom, ginger, cinnamon",
     "sized": true,
     "aliases": [
      "jubani",
      "jabani",
      "jubuni"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "qishr": {
     "name": "Qishr",
     "desc": "coffee husks, ginger, cinnamon",
     "sized": true,
     "aliases": [
      "qishr",
      "qisher",
      "kishr"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "radaey": {
     "name": "Rada'ey",
     "desc": "light roast, ginger, cardamom",
     "sized": true,
     "aliases": [
      "radaey",
      "rada'ey",
      "raday"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "adeni_chai": {
     "name": "Adeni Chai",
     "desc": "yemeni black tea, cardamom, nutmeg, evaporated milk",
     "sized": true,
     "aliases": [
      "adeni chai",
      "adeni",
      "aden chai"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "yemeni_tea": {
     "name": "Yemeni Tea",
     "desc": "yemeni black tea, cardamom, cinnamon, cloves",
     "sized": true,
     "aliases": [
      "yemeni tea"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "ginger_milk": {
     "name": "Ginger Milk",
     "desc": "ginger, steamed milk",
     "sized": true,
     "aliases": [
      "ginger milk"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "turkish_coffee": {
     "name": "Turkish Coffee",
     "desc": "dark roast, cardamom (+$1)",
     "sized": true,
     "aliases": [
      "turkish coffee",
      "turkish"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "blonde_arabic_coffee": {
     "name": "Blonde Arabic Coffee",
     "desc": "light roast, saffron, cardamom (+$1)",
     "sized": true,
     "aliases": [
      "blonde arabic coffee",
      "blonde arabic"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "espresso": {
     "name": "Espresso",
     "price": 4.0,
     "aliases": [
      "espresso",
      "double shot"
     ],
     "required_slots": []
    },
    "americano": {
     "name": "Americano",
     "price": 4.5,
     "aliases": [
      "americano"
     ],
     "required_slots": []
    },
    "cappuccino": {
     "name": "Cappuccino",
     "price": 6.0,
     "aliases": [
      "cappuccino",
      "cap"
     ],
     "required_slots": []
    },
    "macchiato": {
     "name": "Macchiato",
     "price": 5.5,
     "aliases": [
      "macchiato"
     ],
     "required_slots": []
    },
    "caramel_macchiato": {
     "name": "Caramel Macchiato",
     "price": 6.5,
     "aliases": [
      "caramel macchiato"
     ],
     "required_slots": []
    },
    "cortado": {
     "name": "Cortado",
     "price": 5.5,
     "aliases": [
      "cortado"
     ],
     "required_slots": []
    },
    "hot_chocolate": {
     "name": "Hot Chocolate",
     "price": 4.0,
     "aliases": [
      "hot chocolate",
      "hot cocoa"
     ],
     "required_slots": []
    },
    "affogato": {
     "name": "Affogato",
     "price": 7.0,
     "aliases": [
      "affogato"
     ],
     "required_slots": []
    },
    "tima_drink": {
     "name": "Tima Drink",
     "price": 7.0,
     "aliases": [
      "tima drink",
      "tima"
     ],
     "required_slots": []
    },
    "yemeni_latte": {
     "name": "Yemeni Latte",
     "price": 6.5,
     "aliases": [
      "yemeni latte"
     ],
     "required_slots": []
    },
    "mocha_latte": {
     "name": "Mocha Latte",
     "price": 6.5,
     "aliases": [
      "mocha latte",
      "mocha"
     ],
     "required_slots": []
    },
    "matcha_latte": {
     "name": "Matcha Latte",
     "price": 7.0,
     "aliases": [
      "matcha latte",
      "matcha"
     ],
     "required_slots": []
    },
    "pistachio_latte": {
     "name": "Pistachio Latte",
     "price": 7.0,
     "aliases": [
      "pistachio latte"
     ],
     "required_slots": []
    },
    "brown_sugar_latte": {
     "name": "Brown Sugar Latte",
     "price": 6.5,
     "aliases": [
      "brown sugar latte"
     ],
     "required_slots": []
    },
    "latte": {
     "name": "Latte",
     "price": 6.0,
     "desc": "one size only",
     "aliases": [
      "latte"
     ],
     "required_slots": []
    },
    "black_coffee": {
     "name": "Black Coffee",
     "aliases": [
      "black coffee",
      "coffee",
      "drip coffee"
     ],
     "required_slots": [
      "size"
     ]
    },
    "pour_over": {
     "name": "Pour Over",
     "aliases": [
      "pour over",
      "pourover"
     ],
     "required_slots": [
      "size"
     ]
    },
    "cold_brew": {
     "name": "Traditional Cold Brew",
     "desc": "16oz only",
     "aliases": [
      "cold brew",
      "traditional cold brew"
     ],
     "required_slots": []
    },
    "nitro_brew": {
     "name": "Nitro Brew",
     "desc": "16oz only",
     "aliases": [
      "nitro",
      "nitro brew"
     ],
     "required_slots": []
    },
    "iced_coffee": {
     "name": "Iced Coffee",
     "aliases": [
      "iced coffee"
     ],
     "required_slots": [
      "size"
     ]
    },
    "iced_refresher": {
     "name": "Iced Refresher",
     "price": 7.0,
     "desc": "flavors: strawberry, mango, dragon fruit, lemonade",
     "aliases": [
      "refresher",
      "iced refresher"
     ],
     "required_slots": [
      "flavor"
     ]
    },
    "iced_yemeni_tea": {
     "name": "Iced Yemeni Tea",
     "price": 6.0,
     "aliases": [
      "iced yemeni tea"
     ],
     "required_slots": []
    },
    "iced_adeni_chai": {
     "name": "Iced Adeni Chai",
     "price": 6.0,
     "aliases": [
      "iced adeni chai"
     ],
     "required_slots": []
    },
    "iced_qishr": {
     "name": "Iced Qishr",
     "price": 6.0,
     "aliases": [
      "iced qishr"
     ],
     "required_slots": []
    },
    "ginger_tea": {
     "name": "Ginger Tea",
     "sized": true,
     "aliases": [
      "ginger tea"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "peppermint_tea": {
     "name": "Peppermint Tea",
     "sized": true,
     "aliases": [
      "peppermint tea"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "meditative_mind": {
     "name": "Meditative Mind",
     "sized": true,
     "aliases": [
      "meditative mind"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "moroccan_mint_tea": {
     "name": "Moroccan Mint Tea",
     "sized": true,
     "aliases": [
      "moroccan mint tea",
      "moroccan mint"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "clouds_and_mist": {
     "name": "Clouds & Mist",
     "sized": true,
     "aliases": [
      "clouds and mist",
      "clouds & mist"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "english_breakfast": {
     "name": "English Breakfast",
     "sized": true,
     "aliases": [
      "english breakfast"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "morning_mojo": {
     "name": "Morning Mojo",
     "sized": true,
     "aliases": [
      "morning mojo"
     ],
     "required_slots": [
      "vessel",
      "size"
     ]
    },
    "sabaya": {
     "name": "Sabaya",
     "price": 5.0,
     "aliases": [
      "sabaya"
     ],
     "required_slots": []
    },
    "honeycomb": {
     "name": "Khaliat Alnahl (Honeycomb)",
     "price": 7.0,
     "aliases": [
      "honeycomb",
      "khaliat alnahl",
      "honeycomb bread"
     ],
     "required_slots": []
    }
   },
   "modifiers": {
    "pot": {
     "aliases": [
      "pot",
      "for here",
      "dine in",
      "in a pot"
     ],
     "slot": "vessel"
    },
    "cup": {
     "aliases": [
      "cup",
      "to go",
      "on the go",
      "in a cup"
     ],
     "slot": "vessel"
    },
    "small": {
     "aliases": [
      "small",
      "s"
     ],
     "slot": "size"
    },
    "medium": {
     "aliases": [
      "medium",
      "m",
      "regular"
     ],
     "slot": "size"
    },
    "large": {
     "aliases": [
      "large",
      "l",
      "lg"
     ],
     "slot": "size"
    },
    "12oz": {
     "aliases": [
      "12 ounce",
      "twelve ounce"
     ],
     "slot": "size"
    },
    "16oz": {
     "aliases": [
      "16 ounce",
      "sixteen ounce"
     ],
     "slot": "size"
    },
    "20oz": {
     "aliases": [
      "20 ounce",
      "twenty ounce"
     ],
     "slot": "size"
    },
    "skim": {
     "aliases": [
      "skim",
      "skim milk"
     ],
     "slot": "milk"
    },
    "2pct": {
     "aliases": [
      "2%",
      "two percent"
     ],
     "slot": "milk"
    },
    "almond": {
     "aliases": [
      "almond",
      "almond milk"
     ],
     "slot": "milk"
    },
    "soy": {
     "aliases": [
      "soy",
      "soy milk"
     ],
     "slot": "milk"
    },
    "oat": {
     "aliases": [
      "oat",
      "oat milk"
     ],
     "slot": "milk"
    },
    "iced": {
     "aliases": [
      "iced",
      "over ice",
      "cold"
     ]
    },
    "strawberry": {
     "aliases": [
      "strawberry"
     ],
     "slot": "flavor"
    },
    "mango": {
     "aliases": [
      "mango"
     ],
     "slot": "flavor"
    },
    "dragon_fruit": {
     "aliases": [
      "dragon fruit",
      "dragonfruit"
     ],
     "slot": "flavor"
    },
    "lemonade": {
     "aliases": [
      "lemonade"
     ],
     "slot": "flavor"
    },
    "light_roast": {
     "aliases": [
      "light",
      "light roast"
     ],
     "slot": "roast"
    },
    "medium_roast": {
     "aliases": [
      "medium roast"
     ],
     "slot": "roast"
    },
    "dark_roast": {
     "aliases": [
      "dark",
      "dark roast"
     ],
     "slot": "roast"
    },
    "decaf": {
     "aliases": [
      "decaf"
     ],
     "slot": "roast"
    }
   },
   "slots": [
    "vessel",
    "size",
    "milk",
    "flavor",
    "roast",
    "allergen_confirmation"
   ],
   "allergens": [
    "dairy",
    "nuts",
    "peanuts",
    "gluten",
    "soy"
   ],
   "policy": {
    "max_qty_per_item": 25,
    "sold_out_items": [],
    "notes": "Yemeni coffee/tea and organic tea REQUIRE vessel (pot vs cup) and size: pot small/medium/large ($9/$14/$18), cup 12/16/20oz ($4.50/$5.50/$6.50). Espresso drinks are one size - do NOT ask size. Cold brew and nitro are 16oz only; a larger cold brew is 'sorry, we don't have that'. Milk: skim/2% free, almond/soy/oat +$0.50. Iced or frapp +$0.50."
   }
  },
  "deli": {
   "venue_id": "deli",
   "name": "College Town Bagels",
   "source": "menus/sources/ctb_menu_2026-10.pdf (6/26 menu). Curated subset; the PDF has NO coffee/drinks section.",
   "items": {
    "early_bird": {
     "name": "Early Bird",
     "price": 9.5,
     "desc": "chicken sausage, cream cheese, honey, apple, cheddar, egg on sourdough",
     "aliases": [
      "early bird"
     ],
     "required_slots": []
    },
    "ryans_favorite": {
     "name": "Ryan's Favorite",
     "price": 9.7,
     "desc": "egg, sausage, roasted red peppers, arugula, provolone on focaccia",
     "aliases": [
      "ryan's favorite",
      "ryans favorite",
      "ryan"
     ],
     "required_slots": []
    },
    "rise_n_grind": {
     "name": "Rise 'N Grind",
     "price": 11.2,
     "desc": "pastrami, egg, jalapeno cream cheese, roasted red peppers, provolone on croissant",
     "aliases": [
      "rise n grind",
      "rise and grind"
     ],
     "required_slots": []
    },
    "steak_and_eggs": {
     "name": "Steak & Eggs",
     "price": 9.7,
     "aliases": [
      "steak and eggs",
      "steak n eggs"
     ],
     "required_slots": []
    },
    "bus_stop": {
     "name": "Bus Stop",
     "price": 9.2,
     "aliases": [
      "bus stop"
     ],
     "required_slots": []
    },
    "big_buck": {
     "name": "Big Buck",
     "price": 7.05,
     "desc": "egg, peppers, onion, sausage, whole wheat wrap",
     "aliases": [
      "big buck"
     ],
     "required_slots": []
    },
    "round_house": {
     "name": "Round House",
     "price": 10.2,
     "desc": "egg, bacon, sausage, pepper jack, hash brown on rosemary salt bagel",
     "aliases": [
      "round house",
      "roundhouse"
     ],
     "required_slots": []
    },
    "brooklyn_bagel": {
     "name": "Brooklyn Bagel",
     "price": 6.2,
     "desc": "egg, bacon on a bagel",
     "aliases": [
      "brooklyn bagel",
      "brooklyn"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "bronx_bagel": {
     "name": "Bronx Bagel",
     "price": 6.2,
     "desc": "egg, sausage on a bagel",
     "aliases": [
      "bronx bagel",
      "bronx"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "eggs_melissa": {
     "name": "Eggs Melissa",
     "price": 5.5,
     "desc": "egg, cheddar on a bagel",
     "aliases": [
      "eggs melissa",
      "melissa"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "eggs_christina": {
     "name": "Eggs Christina",
     "price": 5.7,
     "desc": "egg, ham on a bagel",
     "aliases": [
      "eggs christina",
      "christina"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "big_sur": {
     "name": "Big Sur",
     "price": 7.5,
     "desc": "sausage, egg, tomato, pepper jack on a bagel",
     "aliases": [
      "big sur"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "california_sunrise": {
     "name": "California Sunrise",
     "price": 7.75,
     "desc": "egg, avocado, red onion, pepper jack on a bagel",
     "aliases": [
      "california sunrise"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "huevos_sonora": {
     "name": "Huevos Sonora",
     "price": 7.7,
     "desc": "egg, avocado, salsa, cheddar, whole wheat wrap",
     "aliases": [
      "huevos sonora",
      "huevos"
     ],
     "required_slots": []
    },
    "power_plant": {
     "name": "The Power Plant",
     "price": 10.2,
     "desc": "JUST egg, Beyond sausage, vegan cheese, plain bagel",
     "aliases": [
      "power plant",
      "the power plant"
     ],
     "required_slots": []
    },
    "green_street": {
     "name": "Green Street",
     "price": 8.5,
     "desc": "pesto, tomato, feta, egg whites, arugula, english muffin",
     "aliases": [
      "green street"
     ],
     "required_slots": []
    },
    "bagel_with_spread": {
     "name": "Bagel with Spread",
     "desc": "any bagel + any spread",
     "aliases": [
      "bagel",
      "bagel with cream cheese",
      "bagel and cream cheese"
     ],
     "required_slots": [
      "bagel",
      "spread"
     ]
    },
    "avocado_toast": {
     "name": "Avocado Toast",
     "price": 6.95,
     "aliases": [
      "avocado toast"
     ],
     "required_slots": []
    },
    "nova_lox_cc": {
     "name": "Nova Lox & Cream Cheese",
     "price": 13.95,
     "desc": "on a bagel",
     "aliases": [
      "nova lox",
      "lox and cream cheese",
      "lox bagel"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "queens": {
     "name": "Queens",
     "price": 8.0,
     "desc": "egg salad, bacon, tomato on a bagel",
     "aliases": [
      "queens"
     ],
     "required_slots": [
      "bagel"
     ]
    },
    "sheldon_court": {
     "name": "Sheldon Court",
     "price": 9.75,
     "desc": "smoked turkey panini",
     "aliases": [
      "sheldon court",
      "sheldon"
     ],
     "required_slots": []
    },
    "renwick_reuben": {
     "name": "Renwick Reuben",
     "price": 10.0,
     "aliases": [
      "renwick reuben",
      "reuben"
     ],
     "required_slots": []
    },
    "ultimate_grilled_cheese": {
     "name": "Ultimate Grilled Cheese",
     "price": 7.25,
     "aliases": [
      "ultimate grilled cheese",
      "grilled cheese"
     ],
     "required_slots": []
    },
    "brain_power": {
     "name": "Brain Power",
     "price": 14.95,
     "desc": "ahi tuna bowl",
     "aliases": [
      "brain power"
     ],
     "required_slots": []
    },
    "bahn_voyage": {
     "name": "Bahn Voyage",
     "price": 11.95,
     "desc": "chicken or tofu",
     "aliases": [
      "bahn voyage",
      "bon voyage"
     ],
     "required_slots": [
      "protein"
     ]
    },
    "green_goddess": {
     "name": "Green Goddess",
     "price": 12.95,
     "aliases": [
      "green goddess"
     ],
     "required_slots": []
    },
    "brekky_bowl": {
     "name": "Brekky Bowl",
     "price": 12.95,
     "aliases": [
      "brekky bowl",
      "breakfast bowl"
     ],
     "required_slots": []
    }
   },
   "modifiers": {
    "plain_bagel": {
     "aliases": [
      "plain",
      "plain bagel"
     ],
     "slot": "bagel"
    },
    "sesame_bagel": {
     "aliases": [
      "sesame",
      "sesame bagel"
     ],
     "slot": "bagel"
    },
    "cinnamon_raisin_bagel": {
     "aliases": [
      "cinnamon raisin"
     ],
     "slot": "bagel"
    },
    "garlic_bagel": {
     "aliases": [
      "garlic",
      "garlic bagel"
     ],
     "slot": "bagel"
    },
    "everything_bagel": {
     "aliases": [
      "everything bagel",
      "everything"
     ],
     "slot": "bagel"
    },
    "rosemary_salt_bagel": {
     "aliases": [
      "rosemary salt"
     ],
     "slot": "bagel"
    },
    "honey_wheat_bagel": {
     "aliases": [
      "honey wheat"
     ],
     "slot": "bagel"
    },
    "onion_bagel": {
     "aliases": [
      "onion bagel"
     ],
     "slot": "bagel"
    },
    "butter": {
     "aliases": [
      "butter"
     ],
     "slot": "spread"
    },
    "cream_cheese": {
     "aliases": [
      "cream cheese",
      "cc"
     ],
     "slot": "spread"
    },
    "scallion_cc": {
     "aliases": [
      "scallion cream cheese",
      "scallion"
     ],
     "slot": "spread"
    },
    "veggie_cc": {
     "aliases": [
      "veggie cream cheese",
      "veggie"
     ],
     "slot": "spread"
    },
    "vegan_cream_cheese": {
     "aliases": [
      "vegan cream cheese"
     ],
     "slot": "spread"
    },
    "peanut_butter": {
     "aliases": [
      "peanut butter",
      "pb"
     ],
     "slot": "spread"
    },
    "nutella": {
     "aliases": [
      "nutella"
     ],
     "slot": "spread"
    },
    "chicken": {
     "aliases": [
      "chicken"
     ],
     "slot": "protein"
    },
    "tofu": {
     "aliases": [
      "tofu"
     ],
     "slot": "protein"
    },
    "with_cheese": {
     "aliases": [
      "with cheese",
      "add cheese"
     ]
    },
    "gluten_free_bread": {
     "aliases": [
      "gluten free",
      "gluten-free bread",
      "gf"
     ],
     "price_add": 1.5
    }
   },
   "slots": [
    "bagel",
    "spread",
    "protein",
    "allergen_confirmation"
   ],
   "allergens": [
    "gluten",
    "dairy",
    "egg",
    "nuts",
    "peanuts",
    "fish",
    "sesame",
    "soy"
   ],
   "policy": {
    "max_qty_per_item": 25,
    "sold_out_items": [],
    "notes": "Breakfast served all day. Bagel sandwiches REQUIRE a bagel choice (plain, sesame, cinnamon raisin, garlic, granola, honey wheat, long island, onion, poppy, rosemary salt, salt, spicy italian, za'atar sesame). Gluten-free bread +$1.50. NO coffee or drinks on this menu. Some items not available at the State St. location."
   }
  },
  "smpl_burger": {
   "venue_id": "smpl_burger",
   "name": "SMPL Burger",
   "source": "Real menu from Gabe, 2026-12-05. Press Bay Alley, Ithaca. Rec24 was recorded here.",
   "items": {
    "double_smash": {
     "name": "Double Cheeseburger",
     "price": 10.0,
     "desc": "2 smashed patties, American cheese, grilled onions, pickles, Smpl sauce",
     "aliases": [
      "double smash",
      "double smashburger",
      "double smash burger",
      "double cheeseburger",
      "double"
     ],
     "required_slots": []
    },
    "triple_smash": {
     "name": "Triple Cheeseburger",
     "price": 13.5,
     "desc": "3 smashed patties, American cheese, grilled onions, pickles, Smpl sauce",
     "aliases": [
      "triple smash",
      "triple smashburger",
      "triple cheeseburger",
      "triple"
     ],
     "required_slots": []
    },
    "fries": {
     "name": "Fries",
     "price": 5.0,
     "aliases": [
      "fries",
      "regular fries",
      "plain fries"
     ],
     "required_slots": []
    },
    "loaded_fries": {
     "name": "Loaded Fries",
     "price": 9.5,
     "desc": "Fries topped with a smashed patty, American cheese, grilled onions, Smpl sauce",
     "aliases": [
      "loaded fries",
      "loaded"
     ],
     "required_slots": []
    },
    "sauce": {
     "name": "Sauce",
     "price": 1.0,
     "desc": "Side of Smpl sauce",
     "aliases": [
      "smpl sauce",
      "side of sauce",
      "extra sauce",
      "sauce on the side"
     ],
     "required_slots": []
    },
    "smpl_meal": {
     "name": "Smpl Meal",
     "price": 16.0,
     "desc": "1x Double Smash Burger, 1x Fries, 1x Soda Can",
     "aliases": [
      "smpl meal",
      "the meal",
      "combo",
      "the combo",
      "smpl combo"
     ],
     "required_slots": [
      "drink"
     ]
    },
    "coke": {
     "name": "Coke",
     "price": 3.0,
     "aliases": [
      "coke",
      "coca cola",
      "coca-cola"
     ],
     "required_slots": []
    },
    "coke_zero": {
     "name": "Coke Zero",
     "price": 3.0,
     "aliases": [
      "coke zero",
      "zero sugar coke"
     ],
     "required_slots": []
    },
    "sprite": {
     "name": "Sprite",
     "price": 3.0,
     "aliases": [
      "sprite"
     ],
     "required_slots": []
    },
    "water": {
     "name": "Water",
     "price": 2.5,
     "aliases": [
      "water",
      "cup of water",
      "water cup",
      "bottle of water"
     ],
     "required_slots": []
    }
   },
   "modifiers": {
    "cheese": {
     "aliases": [
      "american cheese",
      "with cheese"
     ]
    },
    "grilled_onions": {
     "aliases": [
      "onions",
      "grilled onions",
      "with onions"
     ]
    },
    "pickles": {
     "aliases": [
      "pickle",
      "pickles",
      "with pickles"
     ]
    },
    "smpl_sauce": {
     "aliases": [
      "sauce",
      "smpl sauce on it",
      "with sauce"
     ]
    },
    "just_cheese": {
     "aliases": [
      "just cheese",
      "cheese only",
      "only cheese",
      "nothing but cheese"
     ]
    },
    "no_onions": {
     "aliases": [
      "no onions",
      "without onions",
      "hold the onions"
     ]
    },
    "no_pickles": {
     "aliases": [
      "no pickles",
      "without pickles",
      "hold the pickles"
     ]
    },
    "no_sauce": {
     "aliases": [
      "no sauce",
      "without sauce",
      "hold the sauce"
     ]
    },
    "no_cheese": {
     "aliases": [
      "no cheese",
      "without cheese"
     ]
    },
    "everything": {
     "aliases": [
      "everything",
      "everything on it",
      "the works",
      "all the toppings"
     ]
    }
   },
   "slots": [
    "drink",
    "side",
    "allergen_confirmation"
   ],
   "allergens": [
    "dairy",
    "gluten",
    "soy",
    "sesame"
   ],
   "policy": {
    "max_qty_per_item": 25,
    "sold_out_items": [],
    "notes": "Escalate impossible/off-menu/prank requests or quantities above 25. Burgers default to cheese + grilled onions + pickles + Smpl sauce; 'just cheese' means cheese only. Smpl Meal needs a drink choice (Coke, Coke Zero, Sprite). No single/smaller burger exists; no gluten-free bun, shakes, chicken, or onion rings."
   }
  }
 },
 "manifest_seed": "// Recordings the labeler knows about. Paths are relative to labeler/index.html.\n// To add a tape: copy it to data/real/<id>/full.m4a, make a peaks file (see labeler/README.md),\n// and add an entry here plus a <script> tag for its peaks in index.html.\nwindow.RECORDINGS = [\n  {\n    id: \"rec24\",\n    title: \"Recording 24 (counter, 20 min)\",\n    audio: \"../data/real/rec24/full.m4a\",\n    // Drafts from Gabe's notes on 2026-12-05. Times are rough; fix them by ear.\n    seed: {\n      transactions: [\n        { id: \"T1\", start: 109, end: 135, label: \"Double smash, cheese only, for kids\",\n          gold: [{ item: \"double smash\", qty: 1, mods: [\"cheese only\"], for_whom: \"daughter\" },\n                 { item: \"double smash\", qty: 1, mods: [\"cheese only\"], for_whom: \"son (\\\"same\\\")\" }],\n          notes: \"Whisper heard 'let me get soup': probably 'two'. Confirm qty by ear.\" },\n        { id: \"T2\", start: 185, end: 240, label: \"2x double smash + fries\",\n          gold: [{ item: \"double smash\", qty: 2, mods: [\"pickle\", \"cheese\", \"sauce\"], for_whom: \"\" },\n                 { item: \"fries\", qty: 1, mods: [], for_whom: \"\" }],\n          notes: \"Opens with a menu question: 'What comes on the double smash?'\" },\n        { id: \"T3\", start: 820, end: 900, label: \"'Everything on it, no no no actually yeah'\",\n          gold: [], notes: \"Whisper failed here. Needs a full listen. Clarification point at 13:58.\" }\n      ],\n      segments: [\n        { tx: \"T1\", start: 109, end: 135, kind: \"order\", speaker: \"customer\", addressing: \"cashier\",\n          heard: \"double smash, but just cheese ... for my daughter ... let me get two ... for my son too\", draft: true },\n        { tx: \"T2\", start: 200, end: 215, kind: \"order\", speaker: \"customer\", addressing: \"cashier\",\n          heard: \"pickle cheese sauce ... (two of those) ... and some fries\", draft: true },\n        { tx: \"T2\", start: 185, end: 200, kind: \"menu_question\", speaker: \"customer\", addressing: \"cashier\",\n          heard: \"What comes on the double smash?\", draft: true },\n        { tx: \"T3\", start: 838, end: 843, kind: \"should_clarify\", speaker: \"customer\", addressing: \"cashier\",\n          heard: \"(Gabe: agent should ask for clarification here)\", draft: true },\n        { tx: \"T3\", start: 870, end: 880, kind: \"self_correction\", speaker: \"customer\", addressing: \"cashier\",\n          heard: \"everything on it, no no no actually yeah\", draft: true }\n      ]\n    }\n  }\n]"
};
