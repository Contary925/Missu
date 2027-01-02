# Missu — Privacy Policy

**Effective date:** January 2, 2027

## 1. Introduction

This Privacy Policy explains how Missu ("the Bot"), a Discord bot developed and maintained by Aleksey Mytko ("Developer"), collects, uses, stores, and protects information associated with its users.

The Developer aims to minimize unnecessary data collection and protect stored user information through appropriate technical measures.

By using Missu, you acknowledge the practices described in this Privacy Policy.

## 2. Information We Collect

Missu processes information necessary to provide its functionality.

Depending on the features you use, this information may include:

### 2.1 Discord Information

- Discord user ID, used to associate data with an individual user.
- Display name and avatar, when required for interactions, responses, or webhook-based message rendering.
- Message content, when necessary to process commands, detect custom emoji aliases, and provide bot functionality.
- Message attachments, embeds, and reply context when a message containing a recognized alias is re-rendered through a webhook.

Missu does not require access to users' passwords, email addresses, or Discord authentication credentials.

### 2.2 User Preferences and Persistent Data

Missu may store the following information:

- Custom emoji aliases and command configurations.
- Custom reactions and automatic responses.
- Personal playlists and favourite tracks.
- Playlist visibility settings, playlist names and contents, and actions such as creating, renaming, copying, merging or deleting playlists.
- Song feedback and ratings used to personalize music recommendations.
- Interaction statistics, such as hug, kiss, and other interaction counters.
- User-created random selection lists.
- Bot-specific permission settings.
- AI-related history, memories, and notes, where applicable.
- Path of Steel character data and game progress.
- Other configuration data required by individual features.

### 2.3 Music and External Content

When music-related commands are used, Missu may process:

- Search queries.
- User-provided URLs.
- Track titles, metadata, and identifiers.
- Playlist information, including playlist names and saved track references.
- Song ratings and feedback used to select and rank personalized recommendations.
- Listening activity associated with playback, including Discord user IDs, voice-channel IDs, track and playback-session associations, session timestamps and listening durations. Missu uses this information to calculate listening statistics; it does not record voice audio.

Music searches and metadata retrieval may use third-party services and libraries, including yt-dlp. Personalized recommendations may use YouTube Music radio data through `ytmusicapi`.

### 2.4 AI Requests

When AI features are explicitly used, the submitted text is transmitted to OpenRouter for processing by the selected AI model.

The Deep AI feature may additionally use an external web-search service.

Please avoid submitting passwords, authentication tokens, financial information, or other sensitive personal information to AI features.

### 2.5 Custom Emoji Aliases and Webhook Rendering

When custom emoji alias functionality is enabled in a channel, Missu may inspect message content to identify aliases configured by a user or for the server.

If a recognized alias is found, Missu may send a replacement message through a Discord webhook. This may use the original author's display name and avatar to reproduce the message's appearance. Where supported, attachments and embed content are carried over. Reply context may be represented using a link to the original message and, where appropriate, a mention.

The original message is deleted after the webhook message has been sent successfully. This feature therefore requires the bot to process the relevant message content and use the channel permissions needed to manage messages and webhooks.

## 3. How We Use Information

Information processed by Missu is used for providing and maintaining its functionality, including:

- Processing commands and identifying users.
- Maintaining playlists, favourites, song ratings, and preferences.
- Generating personalized music recommendations.
- Resolving custom emoji aliases and rendering messages through webhooks.
- Maintaining user-specific settings and statistics.
- Supporting AI-powered features.
- Maintaining game progress and other interactive features.
- Diagnosing operational problems and maintaining service reliability.

## 4. Data Storage and Security

### 4.1 Encrypted Private Storage

Missu uses a dedicated private storage system (PrivateStore) for persistent user information.

The private vault is encrypted using [age encryption](https://github.com/FiloSottile/age), including hybrid post-quantum encryption based on ML-KEM-768 and X25519.

The encryption process uses public recipient keys, while corresponding private identities are kept separately by the storage operator.

Persistent user data stored in this vault includes playlists, preferences, AI-related data, Path of Steel character saves, and game progress.

The encrypted vault may be synchronized with a Git repository configured by the operator. The vault contents are encrypted before synchronization and are not stored in plaintext in the repository.

### 4.2 SQLCipher Listening Database

Missu also maintains a local SQLCipher-encrypted database for music metadata and playback/listening statistics. It stores track metadata, playback sessions and listening intervals, including the Discord user and voice-channel identifiers and session timing/duration information needed to calculate Music Profile statistics. The database is encrypted using the locally configured `DATABASE_KEY`. It does not store voice recordings or audio.

### 4.3 Other Storage

Not all application files are stored in the encrypted vault.

Certain application configuration files and other non-user-data resources may be stored in ordinary formats, such as JSON. Local application settings and credentials may also be stored outside the vault and protected through filesystem permissions and other configuration measures.

This does not change the encrypted storage of persistent user data described in Section 4.1.

### 4.4 Security Limitations

The Developer takes reasonable measures to protect stored information, including encryption and restricted access to private encryption identities.

However, no storage or transmission method can be guaranteed to be completely secure.

The security of encrypted data also depends on the protection of the corresponding private identities and access credentials.

## 5. Third-Party Services and Data Sharing

Missu relies on external services to provide certain functionality.

### Discord

Discord provides the communication infrastructure through which Missu receives commands and sends responses. Webhook functionality is also provided through Discord's platform.

Information transmitted through Discord is subject to [Discord's Privacy Policy](https://discord.com/privacy).

### OpenRouter

AI requests are forwarded to OpenRouter when users invoke AI-powered features.

The information submitted to these features is processed by OpenRouter and the AI model provider selected for the request.

See [OpenRouter](https://openrouter.ai/) for its applicable privacy and data-handling policies.

### YouTube, YouTube Music, and Media Sources

Music searches, media metadata retrieval, and personalized recommendation lookups may involve YouTube, YouTube Music, and other supported media sources through yt-dlp and `ytmusicapi`.

Requests may contain search queries, track identifiers, or user-provided URLs.

### Genius

Song searches may transmit search terms to the Genius API.

### GitHub

The configured GitHub repository may be used to synchronize application data.

Private user data stored in the PrivateStore vault, including Path of Steel game saves, is encrypted before synchronization. The visibility of repository files depends on the repository's access settings.

The Developer does not control the independent privacy practices of these third-party services.

## 6. Data Retention

User information may remain stored for as long as necessary to provide the Bot's functionality.

Missu does not currently implement a universal automatic expiration period for persistent user data.

Users may request deletion of their associated persistent data by contacting the Developer.

Deletion requests will be reviewed and processed within a reasonable period, subject to applicable legal and technical requirements.

Please note that previously synchronized repository versions and external service records may have separate retention mechanisms.

## 7. Data Deletion Requests

Users may request deletion of information associated with their Discord account.

To submit a request, contact:

**Email:** Contary295@gmail.com

Please include your Discord user ID and specify that you are requesting deletion of your Missu data.

The Developer may request reasonable information to verify ownership of the account before processing a deletion request.

The request may cover:

- User preferences and configuration.
- Playlists and favourites.
- Song ratings and recommendation-related data.
- Listening statistics and associated playback/listening records in the SQLCipher database.
- Interaction statistics.
- Custom emoji aliases and reactions.
- AI-related data stored by Missu.
- Path of Steel character data and game progress.
- Other persistent information associated with the Discord user ID.

Deleting data from Missu does not automatically delete messages, information, or records held by Discord or other third-party services.

## 8. Data Sharing and Disclosure

The Developer does not intentionally make private user records available to other Missu users.

Certain information may be visible through features explicitly designed for sharing, such as publicly accessible playlists or server-wide emoji aliases.

Information may also be transmitted to third-party services as described in Section 5.

The Developer may disclose information where required by applicable law or necessary to address security incidents and protect the service.

## 9. Children's Privacy

Missu is not specifically designed for children.

Users must satisfy Discord's applicable minimum age requirements and any additional age requirements imposed by the laws applicable to them.

The Developer does not knowingly seek to collect additional personal information from children.

## 10. Changes to This Privacy Policy

This Privacy Policy may be updated to reflect changes in the Bot's functionality, data storage architecture, or applicable requirements.

The latest version will always be published at the same URL.

Continued use of Missu following an update constitutes acknowledgement of the revised policy, to the extent permitted by applicable law.

## 11. Contact Information

For privacy-related questions, requests, or concerns, please contact:

**Developer:** Aleksey Mytko ("Kissu")

**Email:** Contary295@gmail.com

---

**Project repository:** https://github.com/Contary925/Missu
