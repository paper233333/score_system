CREATE DATABASE  IF NOT EXISTS `score_management` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;
USE `score_management`;
-- MySQL dump 10.13  Distrib 8.0.43, for Win64 (x86_64)
--
-- Host: localhost    Database: score_management
-- ------------------------------------------------------
-- Server version	9.7.0

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
SET @MYSQLDUMP_TEMP_LOG_BIN = @@SESSION.SQL_LOG_BIN;
SET @@SESSION.SQL_LOG_BIN= 0;

--
-- GTID state at the beginning of the backup 
--

SET @@GLOBAL.GTID_PURGED=/*!80000 '+'*/ '8029bc5a-6865-11f1-b817-d0ad08d04d7a:1-329';

--
-- Table structure for table `appeal`
--

DROP TABLE IF EXISTS `appeal`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `appeal` (
  `id` int NOT NULL AUTO_INCREMENT,
  `score_id` int NOT NULL,
  `student_id` int NOT NULL,
  `reason` text NOT NULL,
  `status` enum('pending','approved','rejected') DEFAULT 'pending',
  `teacher_reply` text,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  `replied_at` datetime DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `score_id` (`score_id`),
  CONSTRAINT `appeal_ibfk_1` FOREIGN KEY (`score_id`) REFERENCES `score` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `appeal`
--

LOCK TABLES `appeal` WRITE;
/*!40000 ALTER TABLE `appeal` DISABLE KEYS */;
/*!40000 ALTER TABLE `appeal` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `class`
--

DROP TABLE IF EXISTS `class`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `class` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(64) NOT NULL,
  `major` varchar(64) DEFAULT NULL,
  `grade` year DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `class`
--

LOCK TABLES `class` WRITE;
/*!40000 ALTER TABLE `class` DISABLE KEYS */;
INSERT INTO `class` VALUES (1,'人工智能1班','人工智能',2024),(2,'人工智能2班','人工智能',2024),(3,'人工智能3班','人工智能',2024);
/*!40000 ALTER TABLE `class` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `course`
--

DROP TABLE IF EXISTS `course`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `course` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(64) NOT NULL,
  `teacher_id` int NOT NULL,
  `credit` int DEFAULT '2',
  `semester` varchar(20) DEFAULT NULL,
  `is_deleted` tinyint NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `course`
--

LOCK TABLES `course` WRITE;
/*!40000 ALTER TABLE `course` DISABLE KEYS */;
INSERT INTO `course` VALUES (1,'高等数学',1,4,'2024-2025-1',0),(2,'大学英语',9,3,'2024-2025-1',0),(3,'数据结构',11,4,'2024-2025-1',0),(4,'数据库原理',1,3,'2024-2025-1',0),(5,'计算机网络',9,3,'2024-2025-2',0),(6,'Python编程',10,3,'2024-2025-1',0);
/*!40000 ALTER TABLE `course` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `grading_template`
--

DROP TABLE IF EXISTS `grading_template`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `grading_template` (
  `id` int NOT NULL AUTO_INCREMENT,
  `course_id` int NOT NULL,
  `usual_percent` int NOT NULL DEFAULT '40',
  `exam_percent` int NOT NULL DEFAULT '60',
  PRIMARY KEY (`id`),
  UNIQUE KEY `course_id` (`course_id`),
  UNIQUE KEY `unique_course` (`course_id`),
  CONSTRAINT `grading_template_ibfk_1` FOREIGN KEY (`course_id`) REFERENCES `course` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `grading_template`
--

LOCK TABLES `grading_template` WRITE;
/*!40000 ALTER TABLE `grading_template` DISABLE KEYS */;
INSERT INTO `grading_template` VALUES (1,1,20,80),(3,6,50,50),(4,2,50,50),(5,4,50,50),(6,3,50,50),(7,5,50,50);
/*!40000 ALTER TABLE `grading_template` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `score`
--

DROP TABLE IF EXISTS `score`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `score` (
  `id` int NOT NULL AUTO_INCREMENT,
  `student_id` int NOT NULL,
  `course_id` int NOT NULL,
  `score` decimal(5,2) DEFAULT NULL,
  `exam_time` datetime DEFAULT CURRENT_TIMESTAMP,
  `is_deleted` tinyint DEFAULT '0',
  `term` varchar(20) DEFAULT NULL,
  `usual_score` decimal(5,2) DEFAULT NULL,
  `exam_score` decimal(5,2) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_score` (`student_id`,`course_id`),
  KEY `course_id` (`course_id`),
  CONSTRAINT `score_ibfk_1` FOREIGN KEY (`student_id`) REFERENCES `user` (`id`) ON DELETE CASCADE,
  CONSTRAINT `score_ibfk_2` FOREIGN KEY (`course_id`) REFERENCES `course` (`id`) ON DELETE CASCADE,
  CONSTRAINT `score_chk_1` CHECK (((`score` >= 0) and (`score` <= 100)))
) ENGINE=InnoDB AUTO_INCREMENT=112 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `score`
--

LOCK TABLES `score` WRITE;
/*!40000 ALTER TABLE `score` DISABLE KEYS */;
INSERT INTO `score` VALUES (1,2,1,53.00,'2026-06-15 10:05:49',0,'2024-2025-1',53.00,53.00),(2,2,2,87.30,'2026-06-15 10:05:49',0,'2024-2025-1',87.30,87.30),(3,3,1,71.30,'2026-06-15 10:05:49',0,'2024-2025-1',71.30,71.30),(13,2,3,76.40,'2026-06-15 17:08:47',0,'2023-2024-1',76.40,76.40),(16,2,4,75.10,'2026-06-15 17:08:47',0,'2023-2024-1',75.10,75.10),(19,2,5,63.20,'2026-06-15 17:08:47',0,'2023-2024-1',63.20,63.20),(25,3,2,75.90,'2026-06-15 17:08:47',0,'2023-2024-1',75.90,75.90),(28,3,3,68.50,'2026-06-15 17:08:47',0,'2023-2024-1',68.50,68.50),(31,3,4,69.80,'2026-06-15 17:08:47',0,'2023-2024-1',69.80,69.80),(34,3,5,94.80,'2026-06-15 17:08:47',0,'2023-2024-1',94.80,94.80),(37,4,1,61.00,'2026-06-15 17:08:47',0,'2023-2024-1',61.00,61.00),(40,4,2,79.00,'2026-06-15 17:08:47',0,'2023-2024-1',79.00,79.00),(43,4,3,74.40,'2026-06-15 17:08:47',0,'2023-2024-1',74.40,74.40),(46,4,4,60.80,'2026-06-15 17:08:47',0,'2023-2024-1',60.80,60.80),(49,4,5,93.60,'2026-06-15 17:08:47',0,'2023-2024-1',93.60,93.60),(52,5,1,90.30,'2026-06-15 17:08:47',0,'2023-2024-1',90.30,90.30),(55,5,2,92.80,'2026-06-15 17:08:47',0,'2023-2024-1',92.80,92.80),(58,5,3,68.80,'2026-06-15 17:08:47',0,'2023-2024-1',68.80,68.80),(61,5,4,79.70,'2026-06-15 17:08:47',0,'2023-2024-1',79.70,79.70),(64,5,5,77.80,'2026-06-15 17:08:47',0,'2023-2024-1',77.80,77.80),(67,6,1,72.00,'2026-06-15 17:08:47',0,'2023-2024-1',72.00,72.00),(70,6,2,97.20,'2026-06-15 17:08:47',0,'2023-2024-1',97.20,97.20),(73,6,3,71.00,'2026-06-15 17:08:47',0,'2023-2024-1',71.00,71.00),(76,6,4,96.30,'2026-06-15 17:08:47',0,'2023-2024-1',96.30,96.30),(79,6,5,63.20,'2026-06-15 17:08:47',0,'2023-2024-1',63.20,63.20),(82,7,1,99.00,'2026-06-15 17:08:47',0,'2023-2024-1',99.00,99.00),(85,7,2,91.50,'2026-06-15 17:08:47',0,'2023-2024-1',91.50,91.50),(88,7,3,85.00,'2026-06-15 17:08:47',0,'2023-2024-1',85.00,85.00),(91,7,4,94.30,'2026-06-15 17:08:47',0,'2023-2024-1',94.30,94.30),(94,7,5,85.90,'2026-06-15 17:08:47',0,'2023-2024-1',85.90,85.90),(97,8,1,82.80,'2026-06-15 17:08:47',0,'2023-2024-1',82.80,82.80),(100,8,2,66.30,'2026-06-15 17:08:47',0,'2023-2024-1',66.30,66.30),(103,8,3,72.10,'2026-06-15 17:08:47',0,'2023-2024-1',72.10,72.10),(106,8,4,60.20,'2026-06-15 17:08:47',0,'2023-2024-1',60.20,60.20),(109,8,5,65.20,'2026-06-15 17:08:47',0,'2023-2024-1',65.20,65.20);
/*!40000 ALTER TABLE `score` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `score_log`
--

DROP TABLE IF EXISTS `score_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `score_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `score_id` int NOT NULL,
  `student_id` int NOT NULL,
  `course_id` int NOT NULL,
  `old_score` decimal(5,2) DEFAULT NULL,
  `new_score` decimal(5,2) DEFAULT NULL,
  `operator_id` int NOT NULL,
  `operation_time` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `score_id` (`score_id`),
  CONSTRAINT `score_log_ibfk_1` FOREIGN KEY (`score_id`) REFERENCES `score` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `score_log`
--

LOCK TABLES `score_log` WRITE;
/*!40000 ALTER TABLE `score_log` DISABLE KEYS */;
INSERT INTO `score_log` VALUES (1,16,2,1,85.50,72.40,1,'2026-06-16 09:07:00'),(2,18,3,1,92.00,72.40,1,'2026-06-16 09:07:11');
/*!40000 ALTER TABLE `score_log` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `user`
--

DROP TABLE IF EXISTS `user`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(32) NOT NULL,
  `password` varchar(128) NOT NULL,
  `role` enum('student','teacher') NOT NULL,
  `real_name` varchar(32) NOT NULL,
  `class_name` varchar(32) DEFAULT NULL,
  `is_deleted` tinyint DEFAULT '0',
  `class_id` int DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `user`
--

LOCK TABLES `user` WRITE;
/*!40000 ALTER TABLE `user` DISABLE KEYS */;
INSERT INTO `user` VALUES (1,'1001','123456','teacher','王老师',NULL,0,NULL),(2,'2026001','123456','student','张三',NULL,0,NULL),(3,'2026002','123456','student','李四',NULL,0,NULL),(4,'2026003','123456','student','陈雅婷','人工智能1班',0,NULL),(5,'2026004','123456','student','刘子轩','人工智能1班',0,NULL),(6,'2026005','123456','student','吴宇航','人工智能2班',0,NULL),(7,'2026006','123456','student','林诗琪','人工智能2班',0,NULL),(8,'2026007','123456','student','郑浩然','人工智能3班',0,NULL),(9,'1002','123456','teacher','李老师',NULL,0,NULL),(10,'1003','123456','teacher','张老师',NULL,0,NULL),(11,'1004','123456','teacher','赵老师',NULL,0,NULL);
/*!40000 ALTER TABLE `user` ENABLE KEYS */;
UNLOCK TABLES;
SET @@SESSION.SQL_LOG_BIN = @MYSQLDUMP_TEMP_LOG_BIN;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-06-16 10:25:34
