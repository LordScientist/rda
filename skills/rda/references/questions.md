# Questions: how vague becomes clear

A vague request isn't a bad one. It means the person knows the feeling they want and not the words for it. Guess, and you build the wrong thing well. Ask twenty questions, and they lose interest. Ask **the two to four that change the design**, in words they can answer in seconds.

## 1. Read the intent first

Look at what they said, how they said it, and what already exists: the project, its content, earlier attempts, their taste profile. Then place the request:

| The request | Example | What to do |
|---|---|---|
| **Exact** | "make this button blue", a finished spec | Ask nothing. Do it. |
| **A known job** | a shopping cart, a sign-in page, a settings screen | Good answers are well known. State your assumptions in one line and start; ask at most one question, only if a wrong guess is expensive ("Do people check out as guests?"). |
| **Taste decides it** | a portfolio, a brand, a launch page, "make it look cool" | Ask two to four questions. Nobody can guess these, however strong the model. |
| **A second try** | "this doesn't land", "not impressed" | Ask what missed before touching anything (step 5). |

Judge by intent, not length. "A shopping cart that feels like unwrapping a gift" is a taste question. A long list of features may leave nothing to ask.

**Words that hide a choice.** Each of these means different things to different people. Never pick one meaning quietly:

- *official, professional*: easy to trust? serious in mood? or only "not silly"?
- *cool, modern, wow*: cinematic? playful? clever? futuristic?
- *clean, simple, minimal*: few things? calm colours? quick to use?
- *like (some site)*: its look, its movement, its confidence, or its layout?

## 2. Choose questions that earn their place

A question is worth asking only if all three are true:

1. **Two different answers would give two visibly different designs.** Say to yourself what each answer changes. If nothing changes, drop it.
2. **You can't find the answer** in the project, the conversation or their past work.
3. **They can answer without design knowledge**, and without thinking for long.

The ones that usually matter most, in this order. Rewrite each for this person and this project; never paste them as they are:

- **The feeling.** What should somebody feel in the first ten seconds? Offer scenes, not adjectives: "as if they'd walked into a quiet gallery at night", "as if someone brilliant just started explaining something", "as if a match is about to begin". This is the question most often skipped, and the one that sinks the most work.
- **What moved them.** "What's something you've seen or made, of any kind, that gave you that feeling? Which second was it?" A site, a film opening, a game menu, a shop, a place.
- **Who the hero is.** The person, the work, the product, or the visitor? Everything on the first screen follows from this.
- **How far to go.** Describe what each choice costs and gives: "It moves like a film: takes a few seconds longer to load, people remember it" or "Still and instant: the words do the work". This is where motion, 3D and sound come up. Don't rule them out without asking.
- **What it must not be.** Especially after an earlier attempt.

Don't ask for colours, fonts, layouts, "any references?" on its own, or the audience if the request already says it. Choosing those is your job.

## 3. Ask well

- **One message, up to four questions.** Use the question tool if there is one. Say in one line what you already understood, so they can correct it.
- **Give two to four options for each,** written for this brief and truly different from each other, and leave room for their own words. Put your suggestion first and say why in a few words.
- **Always allow "surprise me".** It's a real answer: it gives you freedom, so use it.
- **Don't make every option a version of what they liked before.** At least one should be somewhere they haven't been.
- Ask in the same message for anything else you'll need: references they already have, and permission for reviewers (checkpoint 1).
- If they don't answer, or say "just do it", choose, say what you chose, and carry on.

## 4. Say it back, look, then show quick takes

Turn the answers into three sentences and send them: what they want people to feel, who the hero is, how far you'll go, and **what you'll deliberately not do**. That is vague made clear. Put it in the brief.

Words still mislead, so check with pictures before building anything:

1. **Go to the source, not to your memory.** What you remember of good design is old, blurred and the same for every project. Prepare the visit with one command: it shows what earlier projects already learned about this kind of thing, gives a ready search for the subject and for the feeling on every site, and starts the table.

   ```bash
   python3 scripts/study.py "portfolio website" --feeling "one light carving a face"
   ```

   Open the addresses in a browser tool, several tabs at once, because loading is the slow part. Scroll past the first screen, and keep a picture of each. **Then go inside the best two or three live sites** and scroll to the end: a cover shows the paint, the inside shows the idea.

   Write what you learned in `.rda/learned.md`, under 700 words, naming the source of each point. The notes keep your head clear, so you don't need all the pictures at once. **But build with the few you are using open in front of you**: what you remember of a picture is already duller than the picture. Then pass the gate, which isn't optional, and a slow connection only means waiting longer:

   ```bash
   python3 scripts/looked.py .rda/research.md
   ```

2. **Show the user a wall** of six to nine numbered pictures from what you found, from at least four different worlds (dark and warm, bright and plain, vast, tiny, drawn, technical), before making anything. Nine dark portraits are one picture. If they like something but it doesn't excite them, drop that kind and search somewhere else: "Which numbers pull you in? Which push you away?" Reacting to a picture takes them two seconds and tells you more than any answer in words. Write what the ones they chose have in common, as a reason. If they send a picture of their own, it outranks everything here.
3. **Invent freely.** Close the galleries and write at least twelve moments that could give that feeling (`references/spark.md`, step 4). Only the brief, the user's own words and choices, and their "never" list apply. Don't look up rules yet, don't check whether it's hard, and don't rebuild one of the pictures.
4. **Make three to five quick takes** of the best, each a few seconds of one moment, live and moving, rough everywhere else. No menus, no other sections, one real line of text. They must differ in *feeling*, not only in look. Say in one line which feeling each is after.
5. **Write down which one you expect them to pick, and why** (`references/taste.md`, "Predict, then check"). Don't tell them.
6. **Cut every take that fails the eye test** (`references/spark.md`, step 5). Fewer is better: one ugly or puzzling take costs you their trust in the rest.
7. **Show them together** and ask for a reaction, not an analysis: "Which one makes you lean in? Which is a no?" A fast "no" here costs minutes. The same "no" after a full build costs a day.

If all of them miss, ask step 5 and make new ones. Don't move on with "the least bad".

Skip the takes for a known job, a light pass or a quiet tool.

## 5. When something doesn't land

Don't defend it, and don't fix details. Ask one question that tells you *which part* missed, using what's in front of them:

> Which is closest?
> - **The idea**: I don't care about this concept.
> - **The feeling**: good idea, wrong mood (too playful, too cold, too loud).
> - **The look**: right mood, but it doesn't look good enough.
> - **It isn't me**: it could belong to somebody else.
> - **I don't get it**: what is that thing?

Each answer sends you somewhere different: new moments; the same idea in another mood; better craft; back to who they are; something the eye knows already. If they've told you plainly, don't ask again. Two misses for the same reason mean your understanding is wrong, so ask again about the feeling before making a third.
