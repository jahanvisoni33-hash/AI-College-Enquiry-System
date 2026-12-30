-- Safe sample data for the existing course-level placement_records table.
-- These values are fictional test examples, not verified ACNJ University outcomes.
-- Run only after the existing courses and placement_records tables are available.
USE `college_enquiry`;

-- Seed only when this table was empty before the script started. Re-running this
-- script therefore does not add further sample rows or touch existing records.
SET @acnj_placement_seed_allowed := NOT EXISTS (
  SELECT 1 FROM `placement_records` LIMIT 1
);

INSERT INTO `placement_records` (
  `course_id`, `academic_year`, `eligible_students`, `students_placed`,
  `placement_percentage`, `highest_package`, `average_package`, `lowest_package`,
  `companies_visited`, `internships_count`, `top_recruiters`, `report_status`
)
SELECT c.`course_id`, '2025-26', 10, 7, 70.00, 6.00, 4.20, 3.00, 3, 4,
       'DEMO ONLY: Sample Software Co., Sample Analytics Co. (fictional test names)', 'Simulated'
FROM `courses` c
WHERE c.`course_name` = 'Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)'
  AND @acnj_placement_seed_allowed
  AND NOT EXISTS (
    SELECT 1 FROM `placement_records` p
    WHERE p.`course_id` = c.`course_id` AND p.`academic_year` = '2025-26'
  );

INSERT INTO `placement_records` (
  `course_id`, `academic_year`, `eligible_students`, `students_placed`,
  `placement_percentage`, `highest_package`, `average_package`, `lowest_package`,
  `companies_visited`, `internships_count`, `top_recruiters`, `report_status`
)
SELECT c.`course_id`, '2025-26', 8, 5, 62.50, 4.50, 3.40, 2.50, 2, 3,
       'DEMO ONLY: Sample Support Services, Sample Web Studio (fictional test names)', 'Simulated'
FROM `courses` c
WHERE c.`course_name` = 'Bachelor of Computer Applications (BCA)'
  AND @acnj_placement_seed_allowed
  AND NOT EXISTS (
    SELECT 1 FROM `placement_records` p
    WHERE p.`course_id` = c.`course_id` AND p.`academic_year` = '2025-26'
  );

INSERT INTO `placement_records` (
  `course_id`, `academic_year`, `eligible_students`, `students_placed`,
  `placement_percentage`, `highest_package`, `average_package`, `lowest_package`,
  `companies_visited`, `internships_count`, `top_recruiters`, `report_status`
)
SELECT c.`course_id`, '2025-26', 9, 6, 66.67, 5.00, 3.80, 2.80, 3, 2,
       'DEMO ONLY: Sample Business Group, Sample Finance House (fictional test names)', 'Simulated'
FROM `courses` c
WHERE c.`course_name` = 'Master of Business Administration (MBA)'
  AND @acnj_placement_seed_allowed
  AND NOT EXISTS (
    SELECT 1 FROM `placement_records` p
    WHERE p.`course_id` = c.`course_id` AND p.`academic_year` = '2025-26'
  );
