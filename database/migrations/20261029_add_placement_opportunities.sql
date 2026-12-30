-- Adds individual company/job placement listings without changing the existing
-- course-level `placement_records` summary table.
-- Every supplied row is explicitly marked DEMO and must not be reported as
-- verified ACNJ placement data.

USE `college_enquiry`;

CREATE TABLE IF NOT EXISTS `placement_opportunities` (
  `opportunity_id` int NOT NULL AUTO_INCREMENT,
  `course_id` int NOT NULL,
  `company_name` varchar(150) NOT NULL,
  `job_role` varchar(150) NOT NULL,
  `eligibility` text NOT NULL,
  `package_lpa` decimal(8,2) NOT NULL,
  `location` varchar(150) NOT NULL,
  `placement_year` varchar(9) NOT NULL,
  `record_status` enum('DEMO','VERIFIED') NOT NULL DEFAULT 'DEMO',
  `source_note` varchar(255) NOT NULL,
  PRIMARY KEY (`opportunity_id`),
  UNIQUE KEY `unique_company_role_year_location` (`company_name`,`job_role`,`placement_year`,`location`),
  KEY `placement_opportunities_course_year` (`course_id`,`placement_year`),
  CONSTRAINT `placement_opportunities_course_fk`
    FOREIGN KEY (`course_id`) REFERENCES `courses` (`course_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Demo-only examples. `INSERT ... SELECT ... WHERE NOT EXISTS` makes rerunning
-- this migration safe and ties each example to the matching existing course.
INSERT INTO `placement_opportunities`
  (`course_id`,`company_name`,`job_role`,`eligibility`,`package_lpa`,`location`,`placement_year`,`record_status`,`source_note`)
SELECT c.`course_id`, 'DEMO ONLY - Sample Software Co.', 'Junior Software Developer',
       'B.Tech CSE; sample eligibility for testing only.', 4.50, 'Demo City', '2025-26', 'DEMO',
       'Synthetic demo record; not an ACNJ employer or placement result.'
FROM `courses` c
WHERE c.`course_name` = 'Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)'
  AND NOT EXISTS (
    SELECT 1 FROM `placement_opportunities` p
    WHERE p.`company_name` = 'DEMO ONLY - Sample Software Co.'
      AND p.`job_role` = 'Junior Software Developer'
      AND p.`placement_year` = '2025-26'
      AND p.`location` = 'Demo City'
  );

INSERT INTO `placement_opportunities`
  (`course_id`,`company_name`,`job_role`,`eligibility`,`package_lpa`,`location`,`placement_year`,`record_status`,`source_note`)
SELECT c.`course_id`, 'DEMO ONLY - Sample Analytics Co.', 'Business Data Analyst',
       'MBA; sample eligibility for testing only.', 5.00, 'Demo City', '2025-26', 'DEMO',
       'Synthetic demo record; not an ACNJ employer or placement result.'
FROM `courses` c
WHERE c.`course_name` = 'Master of Business Administration (MBA)'
  AND NOT EXISTS (
    SELECT 1 FROM `placement_opportunities` p
    WHERE p.`company_name` = 'DEMO ONLY - Sample Analytics Co.'
      AND p.`job_role` = 'Business Data Analyst'
      AND p.`placement_year` = '2025-26'
      AND p.`location` = 'Demo City'
  );

INSERT INTO `placement_opportunities`
  (`course_id`,`company_name`,`job_role`,`eligibility`,`package_lpa`,`location`,`placement_year`,`record_status`,`source_note`)
SELECT c.`course_id`, 'DEMO ONLY - Sample Finance Co.', 'Accounts Associate',
       'B.Com; sample eligibility for testing only.', 3.25, 'Demo City', '2025-26', 'DEMO',
       'Synthetic demo record; not an ACNJ employer or placement result.'
FROM `courses` c
WHERE c.`course_name` = 'Bachelor of Commerce (B.Com)'
  AND NOT EXISTS (
    SELECT 1 FROM `placement_opportunities` p
    WHERE p.`company_name` = 'DEMO ONLY - Sample Finance Co.'
      AND p.`job_role` = 'Accounts Associate'
      AND p.`placement_year` = '2025-26'
      AND p.`location` = 'Demo City'
  );
