## ADDED Requirements

### Requirement: Firebase IPA handed to e2e
When the app job builds an installable iOS IPA for Firebase and e2e covers ios, it SHALL upload that IPA as artifact `e2e-app-ios-device`, alongside the simulator build `e2e-app-ios`.

#### Scenario: Develop deploy with e2e
- **WHEN** the develop button runs with app, ios and e2e ticked and `firebase_groups` set
- **THEN** artifact `e2e-app-ios-device` holds the develop IPA that went to Firebase

#### Scenario: e2e only
- **WHEN** only e2e is ticked
- **THEN** no `e2e-app-ios-device` artifact is uploaded and iOS e2e uses the simulator
