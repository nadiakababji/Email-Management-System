from flask import Blueprint, redirect

main= Blueprint("main",__name__,template_folder="templates")

@main.route("/")
def home():
    return redirect("/admin/")

