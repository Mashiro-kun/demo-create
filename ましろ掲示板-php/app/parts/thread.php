<?php

include_once("./app/database/connect.php");


include("app/functions/comment_get.php");



?>

<div class="threadwrapper">
        <div class="childwrapper">
             <div class="threadTitle">
                 <span>【タイトル】</span>
                <h1>掲示板作成デモ</h1>
            </div>
            <?php include("commentSection.php");?>
           <?php include("commentForm.php");?>
                </div>
    </div>