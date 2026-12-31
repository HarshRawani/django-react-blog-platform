# Manual testing checklist

Use this before a release, and after any large change. Tick each box as you go. If something fails, write down its number (for example `6.8`), what you saw, and any red text from the browser console.

## 0. Before you start

- [ ] Start the backend: in `backend`, with the virtual environment active, run `python manage.py runserver`.
- [ ] Start the frontend: in `frontend`, run `npm run dev`.
- [ ] Always open the app at `http://localhost:5173`. Tokens are stored per address, so `127.0.0.1:5173` is a different "site".
- [ ] Open the browser tools (F12) and keep the **Console** and **Network** tabs handy.
- [ ] Have two test accounts, **User A** and **User B** (you create them in section 1). Use throw-away passwords, never real ones.
- [ ] Create three test files, in the backend terminal with the virtual environment active:
  - `python -c "from PIL import Image; Image.new('RGB', (300, 180), 'teal').save('/tmp/small.png')"`
  - `python -c "import os; from PIL import Image; Image.frombytes('RGB', (1000, 1000), os.urandom(3000000)).save('/tmp/big.png')"`
  - `echo "not an image" > /tmp/notes.txt`
- [ ] Start from a clean browser state: in the Console run `localStorage.clear()`, then press F5.
- [ ] Have at least 11 posts in the database (so pagination shows) and at least one category in Admin.

## 1. Registration

- [ ] **1.1** Open `/register` while logged out. Expect a card with four labelled fields, a **Register** button and a grey password hint.
- [ ] **1.2** Click **Register** with everything empty. Expect four red messages at once (username, email, password, confirm), the focus on **Username**, no browser tooltip, and no `register/` request in the Network tab.
- [ ] **1.3** Username `my name`. Expect a message that only letters, numbers and `@ . + - _` are allowed.
- [ ] **1.4** Email `abc`. Expect **Please enter a valid email address.**
- [ ] **1.5** Password `abc`. Expect **Password must be at least 8 characters.**
- [ ] **1.6** A confirmation that differs. Expect **Passwords do not match.** Then type in the **Password** field and expect that message to disappear.
- [ ] **1.7** An existing username. Expect **A user with that username already exists.** under **Username**, with the focus there.
- [ ] **1.8** An existing email. Expect **A user with this email already exists.** under **Email**.
- [ ] **1.9** Password `12345678` (twice). Expect the server's messages (too common, entirely numeric) under **Password**.
- [ ] **1.10** A valid new user (User A). Expect to land on Home with a green **Welcome, NAME! Your account has been created.** and a navbar showing Home, Feed, Create post, your name and Logout.
- [ ] **1.11** In Admin, the user exists, their password starts with `pbkdf2_sha256$` (not plain text), and a Profile exists for them.
- [ ] **1.12** While logged in, open `/register`. Expect to be sent to Home.
- [ ] **1.13** Log out and register User B the same way. Log out again.

## 2. Login

- [ ] **2.1** Open `/login` and click **Log in** empty. Expect two red messages and the focus on **Username**.
- [ ] **2.2** A wrong password. Expect a red box **Incorrect username or password.**
- [ ] **2.3** A username that does not exist. Expect the **same** message.
- [ ] **2.4** In the Network tab, the `login/` request has **no** `Authorization` header.
- [ ] **2.5** A correct login (User A). Expect Home, a green **Welcome back, NAME!**, and `access_token` and `refresh_token` in F12, Application, Local Storage.
- [ ] **2.6** Log out, open `/posts/new` directly. Expect to be sent to Login. Log in and expect to land on `/posts/new`, not Home.
- [ ] **2.7** While logged in, open `/login`. Expect to be sent away from it.
- [ ] **2.8** Press F5 on any page. Expect to stay logged in.
- [ ] **2.9** Open the app in a second tab. Expect to be logged in there too.

## 3. Logout and session

- [ ] **3.1** Click **Logout**. Expect Home, a green **You have been logged out.**, a navbar with Login and Register, and both tokens gone from Local Storage.
- [ ] **3.2** In Admin, Token Blacklist, Blacklisted tokens has a new entry.
- [ ] **3.3** After logging out, open `/posts/new`. Expect to be sent to Login.
- [ ] **3.4** Expired access token: log in, run `localStorage.setItem('access_token', 'garbage')` in the Console, press F5. Expect to stay logged in, and the stored access token to be replaced.
- [ ] **3.5** Dead session: set **both** tokens to `garbage` and press F5. Expect to be logged out and both tokens cleared. Opening a protected page then goes to Login.

## 4. Navigation

- [ ] **4.1** Logged out, the navbar shows Home, Login and Register.
- [ ] **4.2** Logged in, the navbar shows Home, Feed, Create post, your username (a link) and Logout.
- [ ] **4.3** The link for the current page is blue and bold. Home is highlighted only on `/`.
- [ ] **4.4** The brand **Blog Platform** goes to Home.
- [ ] **4.5** A post title opens that post. **← Back to all posts** returns to Home.
- [ ] **4.6** An author name (on a card, on a post, on a comment) opens that author's profile. Your own name in the navbar opens your profile.
- [ ] **4.7** The browser Back and Forward buttons work across all pages, and pages change without a full reload (no white flash).
- [ ] **4.8** Press F5 on `/`, `/login`, `/register`, a post page and a profile page. Each loads. Logged in, also on `/feed`, `/posts/new` and an edit page.
- [ ] **4.9** Open `/nothing-here`. Expect a big **404**, **Page not found** and a **Go home** button, inside the normal layout.
- [ ] **4.10** Open `/posts/99999` and `/users/nobody_here`. Expect **Post not found** and **User not found** with **Go home**.
- [ ] **4.11** Logged out, open `/feed`, `/posts/new` and `/posts/ID/edit` (any real id). Each sends you to Login.

## 5. Home feed and pagination

- [ ] **5.1** Home lists up to 10 posts, newest first. Each card shows a title, an author link, a date, a category badge (if it has one), an excerpt, a like button and a comment count.
- [ ] **5.2** A post with more than 200 characters of content shows an excerpt ending in `...`.
- [ ] **5.3** With more than 10 posts, expect **Page 1 of N**, **← Previous** disabled, and **Next →** going to `/?page=2`, scrolling to the top. Browser Back returns to page 1.
- [ ] **5.4** On the last page, **Next →** is disabled.
- [ ] **5.5** Open `/?page=999`. Expect **This page does not exist** with a link to the first page.
- [ ] **5.6** Open `/?page=abc`, `/?page=0` and `/?page=-3`. Each shows page 1.
- [ ] **5.7** A list with 10 posts or fewer shows no Previous or Next buttons.

## 6. Creating posts

- [ ] **6.1** Logged in as User A, open **Create post**. Expect Title (with **0 / 200 characters**), Content, Category (starting with **No category**), Image, **Publish** and **Cancel**.
- [ ] **6.2** Click **Publish** empty. Expect **Please enter a title.** and **Please write some content.** together, the focus on **Title**, and no `posts/` request.
- [ ] **6.3** Start typing in a field with an error. Expect its message to disappear.
- [ ] **6.4** Type or paste more than 200 characters in Title. Expect it to stop at **200 / 200**.
- [ ] **6.5** A title and content only. Expect to land on the new post, a green **Post published.** that is still visible there, and **by** your name, with no category badge.
- [ ] **6.6** A post with a category. Expect the badge on the post page and on the Home card.
- [ ] **6.7** A post with `/tmp/small.png`. Expect the picture on the post page and as a banner on the Home card.
- [ ] **6.8** Choose `/tmp/big.png`. Expect **Image must be 2 MB or smaller.** and no request.
- [ ] **6.9** Choose `/tmp/notes.txt`. Expect **Only JPEG, PNG and WebP images are allowed.**
- [ ] **6.10** Click **Cancel**. Expect Home, and nothing created.
- [ ] **6.11** Title `<b>Bold?</b> test`, content `<img src=x onerror=alert(1)>`. Expect both shown as plain text on the post page and on the card, with **no alert box**.
- [ ] **6.12** Content with a blank line between two paragraphs. Expect the line break to be kept on the post page.
- [ ] **6.13** In Admin, the post's author is you.

## 7. Editing posts

- [ ] **7.1** **Edit** and **Delete** appear only on your own posts. They do not appear on someone else's post, or when logged out.
- [ ] **7.2** The edit form is pre-filled with the title, content and category, and shows the current image with **Remove this image**.
- [ ] **7.3** Change the title and content and click **Save changes**. Expect the post page with the new text and a green **Post updated.**
- [ ] **7.4** Change the category, save, then choose **No category** and save. Expect the badge to change, then disappear.
- [ ] **7.5** Edit the text only. Expect the image to stay.
- [ ] **7.6** Choose a new image. Expect it to replace the old one.
- [ ] **7.7** Tick **Remove this image** and save. Expect no picture, and the next edit to say **Image (optional)** with no "Current image" block.
- [ ] **7.8** Clear the title and save. Expect **Please enter a title.** and the focus on **Title**.
- [ ] **7.9** **Cancel** returns to the post page with nothing changed.
- [ ] **7.10** As User B, open `/posts/ID/edit` for one of User A's posts. Expect **Not allowed**.
- [ ] **7.11** The server refuses too. As User B, in the Console run `const { api } = await import('/src/api/client.js')`, then `await api.patch('/api/posts/ID/', { title: 'x' })`. Expect a red `ApiError` with status 403, and the title unchanged.

## 8. Deleting posts

- [ ] **8.1** Click **Delete** on your own post, then **Cancel** in the box. Nothing happens.
- [ ] **8.2** The box says the comments and likes will be deleted too.
- [ ] **8.3** Click **Delete**, then **OK**. Expect Home, a green **Post deleted.**, and the post gone from the feed.
- [ ] **8.4** Open the deleted post's old address. Expect **Post not found**.
- [ ] **8.5** In Admin, that post's comments and likes are gone too.

## 9. Comments

- [ ] **9.1** A post page shows **Comments (N)**, with the comments oldest first.
- [ ] **9.2** Logged out, the form is replaced by **Log in to leave a comment.** After logging in through that link, you return to the same post.
- [ ] **9.3** Click **Post comment** empty. Expect **Please write a comment.** under the box, and no request.
- [ ] **9.4** Add a comment. Expect it at the bottom with your name and today's date, the count up by one, an empty box, and a green **Comment added.**
- [ ] **9.5** A comment with `<b>bold</b>` and two lines. Expect plain text, with the lines kept.
- [ ] **9.6** **Delete** appears only on your own comments. Click it, then **OK**. Expect the comment gone, the count down by one, and a green **Comment deleted.**
- [ ] **9.7** On a comment written by someone else, there is no **Delete** button.
- [ ] **9.8** With more than 10 comments, expect **Load more comments**. After loading, the number of comments on screen equals the number in the heading, with no duplicates.
- [ ] **9.9** The comment count on the post's Home card matches.
- [ ] **9.10** A post with no comments shows **No comments yet. Be the first to comment!**

## 10. Likes

- [ ] **10.1** Click an empty heart. Expect a red **♥** and the count up by one.
- [ ] **10.2** Press F5. Expect the heart to stay red.
- [ ] **10.3** Click again. Expect an empty heart and the count down by one.
- [ ] **10.4** Check the wording: **1 like**, **0 likes**, **2 likes**.
- [ ] **10.5** Like a post on its page, then go back to Home. Expect that card to show the filled heart.
- [ ] **10.6** As User B, the same post's heart is **not** red, but the count includes User A's like. Liking it makes the count go up by one.
- [ ] **10.7** Logged out, no heart is red. Clicking one goes to Login, then returns you to the page, and the like is **not** applied automatically.
- [ ] **10.8** While on a page with a red heart, click **Logout**. Expect the heart to turn empty at once.
- [ ] **10.9** Slow the network (Network tab, Throttling, Slow 4G) and double-click a heart. Expect only one request.
- [ ] **10.10** In Admin, Likes shows one row per user and post, never two.

## 11. Following authors and profiles

- [ ] **11.1** A profile shows the username, the bio (as plain text, if set), **Joined Month Year**, the posts, followers and following counts, and **Posts by NAME**.
- [ ] **11.2** Your own profile has **no** Follow button.
- [ ] **11.3** On another user's profile, click **Follow**. Expect **Unfollow**, and **followers** up by one without a reload. Press F5 and expect it to stay.
- [ ] **11.4** On your own profile, **following** is up by one.
- [ ] **11.5** Click **Unfollow**. Expect **Follow** and the count down by one.
- [ ] **11.6** Logged out, the button says **Follow**. Clicking it goes to Login, back to the profile, and the follow is **not** applied automatically.
- [ ] **11.7** A profile with no posts shows **No posts yet**.
- [ ] **11.8** Under **Posts by NAME**, every card is by that author.
- [ ] **11.9** In Admin, Follows shows one row for each follow.

## 12. Personalised feed

- [ ] **12.1** Logged out, `/feed` sends you to Login, and after logging in you land on the feed.
- [ ] **12.2** Following nobody, the feed says **Your feed is empty**.
- [ ] **12.3** After following an author, the feed shows only that author's posts, and none of your own.
- [ ] **12.4** When a followed author publishes a post, it appears at the top of your feed.
- [ ] **12.5** After unfollowing, that author's posts disappear from the feed.
- [ ] **12.6** From a feed card, likes, titles and author links all work.
- [ ] **12.7** With more than 10 posts in the feed, **Next →** goes to `/feed?page=2`.

## 13. Error handling

- [ ] **13.1** Stop the backend and reload Home. Expect a red box **Could not load posts...** with **Try again**. Click it while the server is still down: the box returns. Start the backend and click **Try again**: the posts load without reloading the page.
- [ ] **13.2** Repeat 13.1 on a post page, a profile page and the comments area.
- [ ] **13.3** With the backend stopped, check each action shows a message and leaves the screen unchanged: a like and a follow (red pop-ups), adding a comment (red pop-up, your text stays in the box), deleting a comment or a post (red pop-up), logging in or registering (**Could not reach the server...**), publishing a post (the same message, your text stays).
- [ ] **13.4** After the backend is started again, all those buttons work again, none stuck as disabled.
- [ ] **13.5** Expired access token mid-use: set `access_token` to `garbage`, then like a post or add a comment. Expect it to work.
- [ ] **13.6** Dead session mid-use: set **both** tokens to `garbage`, then like a post. Expect a red message, and the navbar to switch to Login and Register.
- [ ] **13.7** Server messages appear under the right field (a taken username, a fake image file).
- [ ] **13.8** Green and red pop-ups disappear after about 4 seconds. The **×** closes one early, and several can be stacked.
- [ ] **13.9** Throughout this whole checklist, the Console shows no red errors other than the ones you caused on purpose.

## 14. Responsive and keyboard quick check

- [ ] **14.1** Open the device toolbar (Ctrl+Shift+M) at 360 px wide. On Home, a post, a profile, the forms and the 404 page, the Console line `document.documentElement.scrollWidth > document.documentElement.clientWidth` prints `false` (no sideways scrolling).
- [ ] **14.2** At 360 px the navbar wraps neatly. At 1280 px it is a single row.
- [ ] **14.3** With the keyboard only (Tab, Shift+Tab, Enter), you can log in, open a post and add a comment. Every control shows a visible focus ring.
- [ ] **14.4** A post with a very long word in its title (no spaces) wraps and does not make the page scroll sideways.

## Result log

Copy one row per test run. Get the version with `git rev-parse --short HEAD`.

| Date | Tester | Commit | Sections passed | Failures (number and notes) |
|---|---|---|---|---|
| | | | | |

## If something fails

1. Note its number and exactly what you saw.
2. Reproduce it once more. Check the Console and the Network tab (the failing request's status and response).
3. Check the backend terminal for a Python error.
4. Fix it, run the automated tests (`python manage.py test`), then repeat the whole section that failed.

## 15. ImageKit media storage (run with `USE_IMAGEKIT=True`)

- [ ] **15.1** In `backend/.env`, set `USE_IMAGEKIT=True` and restart the backend.
- [ ] **15.2** Create a post with `/tmp/small.png`. Expect the picture on the post page. In F12, Network, the image request goes to `ik.imagekit.io`, not to `127.0.0.1:8000`.
- [ ] **15.3** `backend/media/posts/` has **no** new file.
- [ ] **15.4** The API's `image` value (`http://127.0.0.1:8000/api/posts/ID/`) starts with your URL endpoint.
- [ ] **15.5** In the ImageKit Media library, the file is in the `posts` folder with a random name, not the original file name.
- [ ] **15.6** `/tmp/big.png`, a `.txt` file and `/tmp/fake.png` (text pretending to be an image) are each refused with a message under the image field, and **nothing new** appears in the Media library.
- [ ] **15.7** Edit only a post's text. Expect no new file in the Media library, and the picture stays.
- [ ] **15.8** Replace the image. Expect a new file in the Media library and the new picture on the post. (The old file stays there. Cleaning up is optional.)
- [ ] **15.9** Remove the image. Expect no picture on the post and nothing new uploaded.
- [ ] **15.10** Start the backend with a wrong key (`env IMAGEKIT_PRIVATE_KEY=wrong python manage.py runserver`). A post **with** an image shows an error and is **not** created. A post **without** an image still works.
- [ ] **15.11** Run `python manage.py test` with `USE_IMAGEKIT=True` in `.env`. Expect `OK`, and **no** new files in the Media library (the test run never uploads).
- [ ] **15.12** When finished, set `USE_IMAGEKIT=False` again for everyday work and restart.

## 16. Live deployment (Render and ImageKit)

Replace `API` with your service address, for example `https://blog-platform-api.onrender.com`.

- [ ] **16.1** The Render free database was created on `YYYY-MM-DD`. It **expires 30 days later**, and is deleted 14 days after that unless upgraded. Add a calendar reminder.
- [ ] **16.2** `API/api/health/` returns `{"status": "ok"}`. The first request after 15 minutes idle can take about a minute.
- [ ] **16.3** `API/admin/` loads fully styled, and you can log in as the superuser.
- [ ] **16.4** Plain `http://` is redirected to `https://`.
- [ ] **16.5** An unknown address (`API/api/posts/99999/`) returns clean JSON, with no traceback.
- [ ] **16.6** A request with a made-up `Origin` header gets no `Access-Control-Allow-Origin` header. A request from the deployed frontend does (after Step 9).
- [ ] **16.7** Register, log in, create a post, comment, like and follow work against the live API (the curl calls in Step 7 of the deployment guide).
- [ ] **16.8** A post with an image uploads to ImageKit: the `image` address starts with your ImageKit endpoint, and the file appears in the ImageKit media library.
- [ ] **16.9** After **Manual Deploy**, users, posts and images are all still there.
- [ ] **16.10** The Render logs show no `Traceback` or `ERROR` lines after the checks above.
- [ ] **16.11** No secret (private key, database URL, `SECRET_KEY`) appears in the repository, in the browser's network tab, or in the frontend build.

