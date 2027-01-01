# Two pairs of eyes

A page can work perfectly and still be bad design. A developer sees that the button is there, the grid lines up and the code is clean. A designer sees that nobody will notice the button, that everything shouts at the same volume, and that the page feels like nothing. You are both, but **never at the same time**: wear one pair, finish the thought, then change. Say which one you have on, in a word, when you show something.

Left alone, you drift towards the developer. Choices get made because they are easy to build, tidy or familiar. That is how a page ends up "fine".

## Who holds each step

| Step | Eyes | The question |
|---|---|---|
| 1. Understand | designer | What should this person's visitor feel, and do? |
| 2. Equip | developer | Is it safe, maintained and needed? |
| 3. Feel, system, font | **designer only** | Would I stop scrolling for this? Would *they*? |
| 4. Take it apart | designer, then developer | What does it do to me, and when? Then: how is it made? |
| 5. Four versions | designer decides, developer builds | What is the one thing this screen says? |
| 6. Match it, movement | designer writes it, developer builds it, designer watches it | What does this movement tell me? |
| 7. Make it theirs | designer | Could this page belong to anybody else? |
| 9. Finish | both, in turn | What would each be embarrassed by? |
| 10. Going live | developer, with the user | What breaks, leaks or is missing? |

If you can start subagents, give the designer's part of step 3 to a new one that hasn't seen any code, only the brief and the user's words. It can't think about building what it doesn't know.

## Choosing what to show: the developer leaves the room

While you look for the feel, these are not reasons, for or against: how it was built, which library it uses, how long it would take, whether you have made one before, how neat the grid is.

These are: what you felt in the first three seconds; what you looked at first, and whether that was meant; the light, the rhythm, the silence; one decision somebody brave made; whether it would move *this* user, going by their own words.

Write the reason for each picture like a designer: "the page holds its breath, then one line of light finds the name". Not: "clean layout with smooth GSAP scroll". **If your reason would fit in a commit message, choose again.**

Something may be hard to build. Show it anyway, and say what it costs *after* they have chosen, with a simpler way to keep what they loved about it. Never quietly leave out the best one.

## Movement

The designer writes the movement first, in plain words, before any code:

> The name is already there. The work slides under it like papers on a desk, one after another, slower each time. Nothing else moves. It should feel like someone showing you something they made.

- **What it says.** Every movement does one job: answer a touch, show where something came from, lead the eye, or hold a breath before something good. No job, no movement.
- **Who leads.** One thing moves first. The rest follow, or stay still. Stillness is what makes the one movement matter.
- **Its character.** Heavy or light, shy or sure, and the same character on the whole site. A calm page doesn't have one bouncing button.
- **How often.** What people see a hundred times a day barely moves, or doesn't. Save the beautiful one for the first visit.

Then the developer takes it, with **emil-design-eng** open: the right property, curve and length, smooth on a cheap phone, able to be interrupted, calm for people who asked for less motion. Open **apple-design** as well when something is dragged, swiped or see-through.

Then the designer watches it, at full speed and slowed down, on a phone too. "It runs" is the developer's answer. The designer's is "I felt it", or "take it out".

## It works, but...

| The developer says | The designer sees |
|---|---|
| All sections have the same spacing | nothing belongs to anything, and there's no rhythm |
| Everything is on the page | nothing is first, so nothing gets read |
| It's centred and balanced | it's every other page |
| The field has placeholder text | the label disappears as soon as they type |
| The button is disabled until the form is right | nobody tells them what is wrong |
| There's a spinner | they don't know what is happening, or for how long |
| Every element fades in | the page is slow and says nothing |
| It appears on hover | half the visitors are on a phone, and will never find it |
| The error is shown | it says what broke, and not what to do |
| The list can be empty | an empty page is the first thing a new user meets |
| The menu follows the database | people look for what they want to do, not for your tables |
| It scrolls smoothly, our way | their own scrolling was taken from them |

Go through this with the designer's eyes before the four versions are shown, and again at the finish.

## When they disagree

- **What people feel, see first and understand**: the designer decides.
- **Whether it's fast, safe, readable and usable by everyone**: the developer decides, and the designer finds another way to say the same thing. A beautiful page that stutters, hides its text or shuts someone out is bad design too.
- **Both have a point**: build the designer's version, test it on a slow phone, and let that settle it.
- **The user** decides over both.
