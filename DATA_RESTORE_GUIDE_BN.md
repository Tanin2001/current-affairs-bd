# পুরোনো Claude Artifact-এর data ফিরিয়ে আনার নির্দেশনা

বর্তমান GitHub website-এর HTML export-এর মধ্যে পুরোনো news/MCQ/jobs/archive data নেই। সেগুলো Claude Artifact-এর নিজস্ব database-এ ছিল। ওই database-এর permission এই GitHub connection-এ নেই; তাই এখানে থেকে সরাসরি উদ্ধার করা সম্ভব নয়।

## একবারের migration
1. পুরোনো Claude Artifact খুলুন: https://claude.ai/artifact/WnB5qqS5HqSKwgLnvWL712
2. Artifact-এর নিজস্ব নিচের navigation-এ **আরও / More** খুলুন (Claude-এর উপরের তিন-ডট menu নয়)।
3. **Admin** খুলুন।
4. **Backup & Import** অংশে **Export to box** চাপুন।
5. Text box-এ তৈরি JSON কপি করুন।
6. JSON-টি ChatGPT-তে পাঠান, অথবা `data/legacy-backup.json` নামে repository-তে রাখুন।

ChatGPT তারপর পুরোনো `editions`, `months`, `years`, `digest`, `prep` এবং job data-কে `data/store.json`-এর বর্তমান format-এ merge করে দেবে। একই date থাকলে newer verified record রেখে archive data সংরক্ষণ করা হবে।

**গুরুত্বপূর্ণ:** export-এর বাইরে থাকা Claude database records বা job documents HTML file থেকে পুনর্গঠন করা যায় না। Backup ছাড়া সেগুলো স্বয়ংক্রিয়ভাবে ফিরিয়ে আনা সম্ভব নয়।
