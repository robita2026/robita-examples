# A helper that answers in a channel

A channel helper answers questions in an RTalk channel from the documents of one project. This example is customer service for AcmeNova, a made-up
company.

1. **Make a project** and upload the five files from `examples/plugins/acmenova-customer-service/docs`.
2. **Make the plugin file:**
   ```bash
   pip install -e tools/robita-plugin-sdk
   robita-plugin pack examples/plugins/acmenova-customer-service -o acmenova.agent-plugin.zip
   ```
3. **Upload it** in the Robita Markt, tab **My Markt**, with the visibility **Private**, and install it.
4. **Add it to a channel:** open the channel in RTalk, then **Helpers**. Choose the plugin and the project, set **Credits per day at most**, and press
   **Add helper**. Only the owner of the team can do this.
5. **Ask:** type `@`, pick the helper and write, for example, "How long is the warranty?"

Now ask something the documents do not contain. A good helper says so and names a contact.

**Before you add one:** everybody in the channel can ask about the whole project, also people who cannot open it. Use a project without confidential
files. The person who added the helper pays for its answers.

A helper has no tools, no memory and no connections. To change how it answers, edit `skills/acmenova-customer-service/SKILL.md`, raise the version in
`plugin.json` and upload it again.
