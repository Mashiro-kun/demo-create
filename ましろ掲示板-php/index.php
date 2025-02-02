<?php

include_once("./app/database/connect.php");
$title = "mashirocode";
//var_dump($title);
//print_r($title);
?>

<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ましろ掲示板</title>
    <link rel="stylesheet" href="./assets/css/style.css">
</head>

<body>
    <?php include("app/parts/header.php");?>
    
    <?php include("app/functions/comment_add.php");?>

    <?php include("app/parts/validation.php");?>

    <!-- スレッドエリア-->
    <?php include("app/parts/thread.php");?>

    <?php include("app/parts/newThreadButton.php");?>
     
</body>
</html>
