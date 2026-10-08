-- 1. DROP ALL FOREIGN KEY CONSTRAINTS CLEANLY
DECLARE @sql NVARCHAR(MAX) = N'';
SELECT @sql += N'ALTER TABLE ' + QUOTENAME(OBJECT_SCHEMA_NAME(parent_object_id)) + N'.' + QUOTENAME(OBJECT_NAME(parent_object_id)) + N' DROP CONSTRAINT ' + QUOTENAME(name) + N';' + CHAR(13)
FROM sys.foreign_keys;
EXEC sp_executesql @sql;
GO

-- 2. DROP ALL EXISTING TABLES & VIEWS
IF OBJECT_ID('dbo.vw_UserLicenceHistory', 'V') IS NOT NULL DROP VIEW dbo.vw_UserLicenceHistory;
IF OBJECT_ID('dbo.ElectronicSignatures', 'U') IS NOT NULL DROP TABLE dbo.ElectronicSignatures;
IF OBJECT_ID('dbo.Licences', 'U') IS NOT NULL DROP TABLE dbo.Licences;
IF OBJECT_ID('dbo.ApplicationLanguages', 'U') IS NOT NULL
    DROP TABLE dbo.ApplicationLanguages;
IF OBJECT_ID('dbo.ApplicationQuestionnaires', 'U') IS NOT NULL DROP TABLE dbo.ApplicationQuestionnaires;
IF OBJECT_ID('dbo.Applications', 'U') IS NOT NULL DROP TABLE dbo.Applications;
IF OBJECT_ID('dbo.Questionnaires', 'U') IS NOT NULL DROP TABLE dbo.Questionnaires;
IF OBJECT_ID('dbo.Languages', 'U') IS NOT NULL DROP TABLE dbo.Languages;
IF OBJECT_ID('dbo.Users', 'U') IS NOT NULL DROP TABLE dbo.Users;
GO

-- 3. USERS TABLE
CREATE TABLE Users (
    UserID INT IDENTITY(1,1) PRIMARY KEY,
    Email NVARCHAR(255) NOT NULL UNIQUE,
    PasswordHash NVARCHAR(255) NOT NULL,
    Role NVARCHAR(20) NOT NULL DEFAULT 'User',
    CreatedAt DATETIME DEFAULT GETDATE()
);

-- 4. LANGUAGES TABLE
CREATE TABLE Languages (
    LanguageID INT IDENTITY(1,1) PRIMARY KEY,
    LanguageCode VARCHAR(10) NOT NULL UNIQUE,
    LanguageName NVARCHAR(100) NOT NULL
);

-- 5. QUESTIONNAIRES TABLE
CREATE TABLE Questionnaires (
    QuestionnaireID INT IDENTITY(1,1) PRIMARY KEY,
    LanguageID INT NOT NULL FOREIGN KEY REFERENCES Languages(LanguageID),
    Title NVARCHAR(200) NOT NULL,
    Scale NVARCHAR(100) NULL,
    Version NVARCHAR(50) NULL
);

-- 6. APPLICATIONS TABLE
CREATE TABLE Applications (
    ApplicationID INT IDENTITY(1,1) PRIMARY KEY,
    UserID INT NOT NULL FOREIGN KEY REFERENCES Users(UserID) ON DELETE CASCADE,
    OrganisationName NVARCHAR(255) NOT NULL,
    OrganisationAddress NVARCHAR(MAX) NULL,
    Postcode NVARCHAR(20) NULL,
    Country NVARCHAR(100) NULL,
    OrganisationType NVARCHAR(100) NULL,
    IsNonProfit BIT NULL,
    ProjectName NVARCHAR(255) NOT NULL,
    TypeOfStudy NVARCHAR(150) NULL,
    Setting NVARCHAR(100) NULL,
    Demographic NVARCHAR(100) NULL,
    GeographicalLocation NVARCHAR(150) NULL,
    CountryOfStudy NVARCHAR(100) NULL,
    LMICStatus NVARCHAR(50) NULL,
    WHORegion NVARCHAR(50) NULL,
    StartDate DATETIME NULL,
    EndDate DATETIME NULL,
    TimePoint1 NVARCHAR(50) NULL,
    TimePoint2 NVARCHAR(50) NULL,
    TimePoint3 NVARCHAR(50) NULL,
    TotalParticipants INT NULL,
    WhichScales NVARCHAR(100) NULL,
    AuthorisedOfficerName NVARCHAR(150) NULL,
    AuthorisedOfficerEmail NVARCHAR(150) NULL,
    AuthorisedOfficerTitle NVARCHAR(100) NULL,
    ApplicationStatus NVARCHAR(30) NOT NULL DEFAULT 'Draft',
    IsDraft BIT NOT NULL DEFAULT 1,
    ApprovalDate DATETIME NULL,
    RejectionReason NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
);

-- 7. APPLICATION QUESTIONNAIRES JUNCTION TABLE
CREATE TABLE ApplicationQuestionnaires (
    ApplicationQuestionnaireID INT IDENTITY(1,1) PRIMARY KEY,
    ApplicationID INT NOT NULL FOREIGN KEY REFERENCES Applications(ApplicationID) ON DELETE CASCADE,
    QuestionnaireID INT NOT NULL FOREIGN KEY REFERENCES Questionnaires(QuestionnaireID),
    IsTranslationRequired BIT DEFAULT 0,
    TargetLanguage NVARCHAR(50) NULL
);

-- 8. APPLICATION LANGUAGES JUNCTION TABLE  created to support the backend ----
CREATE TABLE ApplicationLanguages (
    ApplicationID INT NOT NULL
        FOREIGN KEY REFERENCES Applications(ApplicationID)
        ON DELETE CASCADE,

    LanguageID INT NOT NULL
        FOREIGN KEY REFERENCES Languages(LanguageID),

    PRIMARY KEY (ApplicationID, LanguageID)
);

-- 8. LICENCES TABLE
CREATE TABLE Licences (
    LicenceID INT IDENTITY(1,1) PRIMARY KEY,
    ApplicationID INT NOT NULL UNIQUE FOREIGN KEY REFERENCES Applications(ApplicationID) ON DELETE CASCADE,
    LicenceNumber NVARCHAR(50) NULL UNIQUE,
    FeeExclGST DECIMAL(10,2) NULL,
    IssuedStatus NVARCHAR(30) NOT NULL DEFAULT 'Pending',
    IssueDate DATETIME DEFAULT GETDATE(),
    ExpiryDate DATETIME NULL,
    InvoiceSentDate DATETIME NULL,
    AgreementSentDate DATETIME NULL,
    AgreementReturnedDate DATETIME NULL,
    UserPackageSentDate DATETIME NULL
);

-- 9. ELECTRONIC SIGNATURES TABLE
CREATE TABLE ElectronicSignatures (
    SignatureID INT IDENTITY(1,1) PRIMARY KEY,
    ApplicationID INT NOT NULL FOREIGN KEY REFERENCES Applications(ApplicationID) ON DELETE CASCADE,
    SignerName NVARCHAR(150) NOT NULL,
    SignerEmail NVARCHAR(150) NOT NULL,
    SignatureData NVARCHAR(MAX) NOT NULL,
    SignedAt DATETIME DEFAULT GETDATE()
);
GO

----This code needed to be included for the email automation to work----
CREATE TABLE EmailLog (
    EmailID INT IDENTITY(1,1) PRIMARY KEY,
    ApplicationID INT NULL
        FOREIGN KEY REFERENCES Applications(ApplicationID)
        ON DELETE CASCADE,
    Recipient NVARCHAR(255) NOT NULL,
    Subject NVARCHAR(255) NOT NULL,
    Body NVARCHAR(MAX) NULL,
    EmailType NVARCHAR(40) NOT NULL,
    Status NVARCHAR(20) NOT NULL,
    Error NVARCHAR(MAX) NULL,
    SentByUserID INT NULL,
    SentAt DATETIME DEFAULT GETDATE()
);
GO

-----email automation part ends----

-- 10. USER HISTORY VIEW
CREATE VIEW vw_UserLicenceHistory AS
SELECT 
    u.UserID,
    u.Email AS UserEmail,
    u.Role AS UserRole,
    a.ApplicationID,
    a.ProjectName,
    a.ApplicationStatus,
    a.IsDraft,
    l.LicenceID,
    l.LicenceNumber,
    l.IssuedStatus,
    l.IssueDate,
    l.ExpiryDate
FROM Users u
LEFT JOIN Applications a ON u.UserID = a.UserID
LEFT JOIN Licences l ON a.ApplicationID = l.ApplicationID;
GO

-- 11. INGEST REAL CLIENT RECORD
INSERT INTO Languages (LanguageCode, LanguageName) VALUES ('en', 'English');


-- TEST DATA ONLY
-- Added for local website testing purposes.
-- This creates QuestionnaireID = 1 so the application
-- submission workflow can be tested.
-- Remove or replace before production deployment.


SET IDENTITY_INSERT Questionnaires ON;

INSERT INTO Questionnaires
(
    QuestionnaireID,
    LanguageID,
    Title,
    Scale,
    Version
)
VALUES
(
    1,
    1,
    'HLQ',
    'Health Literacy Questionnaire',
    '1.0'
),
(
    2,
    1,
    'eHLQ',
    'eHealth Literacy Questionnaire',
    '1.0'
);

SET IDENTITY_INSERT Questionnaires OFF;

-- END OF TEST DATA
---Test accound for authorised officer which can be removed later---
INSERT INTO Users (Email, PasswordHash, Role)
VALUES (
    '1235423@officer.ltu.edu.au',
    '$2b$12$NyVgkjUfqWXhXWReXfmcIO7VEtWS7nTjibKXUON59jqcz8AqTU.wa',
    'AuthorisedOfficer'
    
);

-- TEST ADMIN ACCOUNT
-- Added for local project testing purposes only.
-- Email: 2613478@admin.ltu.edu.au
-- Password: AdminTest123!
-- Remove or change before production deployment.

INSERT INTO Users (Email, PasswordHash, Role)
VALUES (
    '2613478@admin.ltu.edu.au',
    '$2b$12$4MQ/yynURQgDQkZ4vsp4LuUUpinwaw39JSVCf4NiGDeBG7Rs3CQES',
    'Admin'
);

INSERT INTO Users (Email, PasswordHash, Role)
VALUES ('natasha.vanantwerpen@adelaide.edu.au', 'HASHED_PASS_PLACEHOLDER', 'User');

-- TESTING ACCOUNT: Added for project testing purposes only.
-- This account can be removed or changed by the project owner later.
INSERT INTO Users (Email, PasswordHash, Role)
VALUES (
    '22221701@students.ltu.edu.au',
    '$2b$12$0VeWCLjSsdzen/iIbRKG2ONFyVwkjJtV90Qh3NF12deXI5ocr92aq',
    'User'
);

DECLARE @NewUserID INT = SCOPE_IDENTITY();

INSERT INTO Applications (
    UserID, OrganisationName, OrganisationAddress, Postcode, Country, 
    OrganisationType, ProjectName, TypeOfStudy, Setting, Demographic, 
    GeographicalLocation, CountryOfStudy, LMICStatus, WHORegion, 
    EndDate, TimePoint1, TimePoint2, TimePoint3, TotalParticipants, 
    WhichScales, AuthorisedOfficerName, AuthorisedOfficerEmail, ApplicationStatus, IsDraft
) 
VALUES (
    @NewUserID, 
    'The University of Adelaide', 
    'The University of Adelaide, North Terrace, Adelaide, SA 5005', 
    '5005', 
    'Australia', 
    'Research organisation (University or Institute)', 
    'The impact of health interventions', 
    'Longitudinal survey (administration two or more times)', 
    'Community', 
    'Over 18', 
    'Any location', 
    'Australia', 
    'High', 
    'Western Pacific', 
    '2024-05-01', 
    '2024-07-15', 
    '2', 
    '140', 
    120, 
    '260', 
    'Sam Smith', 
    'S.smith@testing.edu.au', 
    'Approved', 
    0
);

DECLARE @NewAppID INT = SCOPE_IDENTITY();

INSERT INTO Licences (
    ApplicationID, LicenceNumber, IssuedStatus, IssueDate
) 
VALUES (
    @NewAppID, 'L24039', 'Issued', '2024-05-01'
);
GO