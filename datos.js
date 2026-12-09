// =============================================================
//  BASE DE DATOS DE EJEMPLO (nombres inventados)
//  Cada registro es una persona. Campos:
//    nombre        -> nombre completo del difunto
//    seccion       -> sección del área de nichos
//    fila          -> fila del nicho
//    columna       -> columna del nicho
//    fallecimiento -> fecha (AAAA-MM-DD o DD/MM/AAAA), opcional
//
//  Puedes editar esta lista a mano, o cargar tu Excel (guardado
//  como CSV) desde el panel de administración del kiosco:
//  toca 5 veces el título de la pantalla.
// =============================================================

const DIFUNTOS_EJEMPLO = [
  { nombre: "María Guadalupe Hernández López", seccion: "I", fila: "2", columna: "12", fallecimiento: "2019-03-14" },
  { nombre: "José Luis Martínez Ramírez",      seccion: "I", fila: "1", columna: "8",  fallecimiento: "2020-07-02" },
  { nombre: "Ana Sofía Gutiérrez Peña",        seccion: "II", fila: "3", columna: "4",  fallecimiento: "2018-11-23" },
  { nombre: "Francisco Javier Núñez Ortega",   seccion: "II", fila: "4", columna: "20", fallecimiento: "2021-01-30" },
  { nombre: "Rosa María Castillo Vega",        seccion: "III", fila: "1", columna: "18", fallecimiento: "2017-05-09" },
  { nombre: "Juan Pablo Hernández Ruiz",       seccion: "III", fila: "2", columna: "13", fallecimiento: "2022-09-17" },
  { nombre: "Carmen Patricia Muñoz Delgado",   seccion: "IV", fila: "3", columna: "7",  fallecimiento: "2016-02-11" },
  { nombre: "Miguel Ángel Sánchez Torres",     seccion: "IV", fila: "1", columna: "9",  fallecimiento: "2023-04-05" },
  { nombre: "Teresa de Jesús Flores Mendoza",  seccion: "V", fila: "5", columna: "15", fallecimiento: "2015-12-24" },
  { nombre: "Roberto Carlos Jiménez Cruz",     seccion: "V", fila: "2", columna: "6",  fallecimiento: "2024-06-19" },
  { nombre: "Lucía Fernanda Morales Ibáñez",   seccion: "I", fila: "1", columna: "3",  fallecimiento: "2020-10-08" },
  { nombre: "Pedro Antonio López Hernández",   seccion: "VI", fila: "3", columna: "11", fallecimiento: "2019-08-27" }
];
