<?php

// Аннотированный исходник задания 2 (DVWA sqli_blind, security=low,
// commit 502ac15) с разбором уязвимостей в стиле код-ревью ЛР4.
//
// УЯЗВИМОСТЬ 1 — SQL-инъекция, слепая (CWE-89).
//   $id читается из GET и подставляется конкатенацией прямо в SQL-строку.
//   БД выполняет весь пользовательский ввод как часть запроса, поэтому
//   работают булевы («1' AND '1'='1»), временные («SLEEP») и UNION-техники.
//   Именно эту связку source→sink отслеживает правило php-sql-taint.yml:
//   $_GET['id'] (строка 5) → $query (строка 11/32) → mysqli_query/$DB->query
//   (строка 13/34).
//
// УЯЗВИМОСТЬ 2 — различимый слепой канал (CWE-203).
//   Сервер по-разному отвечает на существующий и несуществующий ID
//   (строки 44–53: текст в теле + заголовок 404). На этом и построены
//   булев тесты sqlmap: TRUE даёт 200 + "User ID exists",
//   FALSE даёт 404 + "MISSING from the database".

if( isset( $_GET[ 'Submit' ] ) ) {
	// Get input
	// Источник tainted-данных: произвольная строка из query string без
	// какой-либо валидации и экранирования (CWE-20: unchecked input).
	$id = $_GET[ 'id' ];
	$exists = false;

	switch ($_DVWA['SQLI_DB']) {
		case MYSQL:
			// Строка 11: точка сборки инъекции — интерполяция $id внутрь
			// кавычек. Payload вроде `1' AND SLEEP(5) AND '1'='1` закрывает
			// кавычку и добавляет произвольный SQL.
			$query  = "SELECT first_name, last_name FROM users WHERE user_id = '$id';";
			try {
				// Строка 13: SINK — выполнение собранной строки как есть.
				// Исправление: подготовить запрос и связать параметр:
				//   $stmt = mysqli_prepare($GLOBALS["___mysqli_ston"],
				//       "SELECT first_name, last_name FROM users WHERE user_id = ?");
				//   mysqli_stmt_bind_param($stmt, 's', $id);
				//   mysqli_stmt_execute($stmt);
				$result = mysqli_query($GLOBALS["___mysqli_ston"],  $query ); // Removed 'or die' to suppress mysql errors
			} catch (Exception $e) {
				print "There was an error.";
				exit;
			}

			$exists = false;
			if ($result !== false) {
				try {
					$exists = (mysqli_num_rows( $result ) > 0);
				} catch(Exception $e) {
					$exists = false;
				}
			}
			((is_null($___mysqli_res = mysqli_close($GLOBALS["___mysqli_ston"]))) ? false : $___mysqli_res);
			break;
		case SQLITE:
			global $sqlite_db_connection;

			// Строка 32: та же инъекция во втором бэкенде — конкатенация
			// в SQL без привязки параметров.
			$query  = "SELECT first_name, last_name FROM users WHERE user_id = '$id';";
			try {
				// Строка 34: SINK для SQLite-ветки ($DB->query($SQL)).
				// Исправление: привязка параметра через prepared statement:
				//   $stmt = $sqlite_db_connection->prepare(
				//       "SELECT first_name, last_name FROM users WHERE user_id = ?");
				//   $stmt->bindValue(1, $id, SQLITE3_TEXT);
				//   $results = $stmt->execute();
				$results = $sqlite_db_connection->query($query);
				$row = $results->fetchArray();
				$exists = $row !== false;
			} catch (Exception $e) {
				$exists = false;
			}

			break;
	}

	if ($exists) {
		// Feedback for end user
		// Канал утечки №1: тело ответа подтверждает существование записи.
		$html .= '<pre>User ID exists in the database.</pre>';
	} else {
		// User wasn't found, so the page wasn't!
		// Канал утечки №2: заголовок 404 меняет HTTP-статус. Связка
		// «статус + текст» делает инъекцию вычислимой для sqlmap.
		header( $_SERVER[ 'SERVER_PROTOCOL' ] . ' 404 Not Found' );

		// Feedback for end user
		$html .= '<pre>User ID is MISSING from the database.</pre>';
	}

}

?>